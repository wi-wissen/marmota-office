/* SPDX-FileCopyrightText: 2026 Marmota Office contributors
 * SPDX-License-Identifier: AGPL-3.0-only
 *
 * marmota-display <program> [arguments]
 *
 * Runs a program whose windows can go full screen on a display of its choice. Wayland offers that
 * (xdg_toplevel.set_fullscreen takes an output), but Electron always leaves the output open, so a slide show could never
 * open on the projector. This sits between the program and the compositor, passes everything on unchanged, and only
 * fills in that one field while the file named by MARMOTA_FULLSCREEN_ON holds a position "x y" of a display.
 * Wayland does not tell a program where its windows are either. The compositor names the display of each window, so the
 * file named by MARMOTA_WINDOW_ON always holds the position of the display with the window used last.
 *
 * If anything is missing or unusual, the program is started directly.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/prctl.h>
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/un.h>
#include <sys/wait.h>
#include <unistd.h>

enum { CHUNK = 65536, FDS = 28, MAX_OBJECTS = 4096, MAX_ON = 4 };
enum kind { REGISTRY, OUTPUT, COMPOSITOR, SURFACE, WM_BASE, XDG_SURFACE, TOPLEVEL };

struct stream { /* one direction of a connection */
    unsigned char data[CHUNK * 2];
    size_t size;
    size_t seen; /* bytes at the front that were already looked at */
    int fds[FDS * 4], count;
};
struct object {
    uint32_t id;
    enum kind kind;
    int x, y;            /* OUTPUT: its position */
    uint32_t of;         /* XDG_SURFACE: its surface, TOPLEVEL: its xdg surface */
    uint32_t on[MAX_ON]; /* SURFACE: the outputs it is on, the newest first */
};

static struct object objects[MAX_OBJECTS];
static int object_count;
static const char *wish_file, *place_file;
static uint32_t used_surface; /* of the window that was active last */

static struct object *find(uint32_t id) {
    for (int i = 0; i < object_count; i++) if (objects[i].id == id) return &objects[i];
    return NULL;
}
/* ids are reused after an object is gone: the newest meaning wins */
static void remember(uint32_t id, enum kind kind, uint32_t of) {
    struct object *o = find(id);
    if (!o) {
        if (object_count == MAX_OBJECTS) return;
        o = &objects[object_count++];
    }
    *o = (struct object){ .id = id, .kind = kind, .of = of };
}
static void forget(uint32_t id) {
    struct object *o = find(id);
    if (o) *o = objects[--object_count];
}
static uint32_t word(const unsigned char *p) { uint32_t v; memcpy(&v, p, 4); return v; }

static uint32_t wanted_output(void) {
    int x, y, found = 0;
    FILE *f = wish_file ? fopen(wish_file, "re") : NULL;
    if (!f) return 0;
    found = fscanf(f, "%d %d", &x, &y) == 2;
    fclose(f);
    for (int i = 0; found && i < object_count; i++)
        if (objects[i].kind == OUTPUT && objects[i].x == x && objects[i].y == y) return objects[i].id;
    return 0;
}

static void look_at_request(unsigned char *m, uint32_t size) {
    uint32_t id = word(m), opcode = word(m + 4) & 0xffff;
    if (id == 1 && opcode == 1 && size == 12) { remember(word(m + 8), REGISTRY, 0); return; } /* wl_display.get_registry */
    struct object *o = find(id);
    if (!o) return;
    if (o->kind == REGISTRY && opcode == 0 && size >= 24) { /* bind: name, interface, version, new id */
        const char *interface = (const char *)m + 16;
        uint32_t length = word(m + 12);
        if (length < 1 || length > size - 24 || interface[length - 1]) return;
        uint32_t new_id = word(m + size - 4);
        if (!strcmp(interface, "wl_output")) remember(new_id, OUTPUT, 0);
        else if (!strcmp(interface, "wl_compositor")) remember(new_id, COMPOSITOR, 0);
        else if (!strcmp(interface, "xdg_wm_base")) remember(new_id, WM_BASE, 0);
    } else if (o->kind == COMPOSITOR && opcode == 0 && size == 12) remember(word(m + 8), SURFACE, 0);
    else if (o->kind == WM_BASE && opcode == 2 && size == 16) remember(word(m + 8), XDG_SURFACE, word(m + 12));
    else if (o->kind == XDG_SURFACE && opcode == 1 && size == 12) remember(word(m + 8), TOPLEVEL, id);
    else if (o->kind == TOPLEVEL && opcode == 11 && size == 12 && word(m + 8) == 0) { /* set_fullscreen(no output) */
        uint32_t output = wanted_output();
        memcpy(m + 8, &output, 4);
    }
}

/* Writes the position of the display the last used window is on, whenever it changes. */
static void tell_place(void) {
    static int x, y, told;
    struct object *surface = find(used_surface), *output = surface && surface->kind == SURFACE ? find(surface->on[0]) : NULL;
    if (!place_file || !output || output->kind != OUTPUT || (told && output->x == x && output->y == y)) return;
    char next[128];
    snprintf(next, sizeof next, "%s.new", place_file);
    FILE *f = fopen(next, "we");
    if (!f) return;
    fprintf(f, "%d %d", output->x, output->y);
    if (fclose(f) || rename(next, place_file)) return;
    x = output->x; y = output->y; told = 1;
}

/* wl_surface.enter and leave */
static void move(struct object *surface, uint32_t output, int enter) {
    uint32_t on[MAX_ON] = { 0 };
    int n = 0;
    if (enter) on[n++] = output;
    for (int i = 0; i < MAX_ON && n < MAX_ON; i++) if (surface->on[i] && surface->on[i] != output) on[n++] = surface->on[i];
    memcpy(surface->on, on, sizeof on);
    if (surface->id == used_surface) tell_place();
}

/* xdg_toplevel.configure: width, height, states */
static void configure(struct object *toplevel, const unsigned char *m, uint32_t size) {
    struct object *xdg = find(toplevel->of);
    uint32_t length = word(m + 16);
    if (!xdg || xdg->kind != XDG_SURFACE || length > size - 20) return;
    for (uint32_t i = 0; i + 4 <= length; i += 4) if (word(m + 20 + i) == 4) { used_surface = xdg->of; tell_place(); } /* activated */
}

static void look_at_event(const unsigned char *m, uint32_t size) {
    uint32_t id = word(m), opcode = word(m + 4) & 0xffff;
    if (id == 1 && opcode == 1 && size == 12) { forget(word(m + 8)); return; } /* wl_display.delete_id */
    struct object *o = find(id);
    if (!o) return;
    if (o->kind == SURFACE && opcode < 2 && size == 12) move(o, word(m + 8), opcode == 0);
    else if (o->kind == TOPLEVEL && opcode == 0 && size >= 20) configure(o, m, size);
    else if (o->kind == OUTPUT && opcode == 0 && size >= 16) { o->x = (int32_t)word(m + 8); o->y = (int32_t)word(m + 12); }
}

/* Looks at every complete message; returns how many bytes can be passed on. */
static size_t look(struct stream *s, int request) {
    while (s->size - s->seen >= 8) {
        unsigned char *m = s->data + s->seen;
        uint32_t size = word(m + 4) >> 16;
        if (size < 8 || size & 3) { s->seen = s->size; break; }
        if (s->size - s->seen < size) break;
        if (request) look_at_request(m, size); else look_at_event(m, size);
        s->seen += size;
    }
    return s->seen;
}

static int receive(int from, struct stream *s) {
    char control[CMSG_SPACE(sizeof(int) * FDS)];
    struct iovec part = { s->data + s->size, sizeof s->data - s->size };
    struct msghdr h = { .msg_iov = &part, .msg_iovlen = 1, .msg_control = control, .msg_controllen = sizeof control };
    ssize_t n = recvmsg(from, &h, MSG_DONTWAIT | MSG_CMSG_CLOEXEC);
    if (n < 0) return errno == EAGAIN || errno == EINTR ? 0 : -1;
    if (n == 0 || h.msg_flags & MSG_CTRUNC) return -1;
    for (struct cmsghdr *c = CMSG_FIRSTHDR(&h); c; c = CMSG_NXTHDR(&h, c)) {
        if (c->cmsg_level != SOL_SOCKET || c->cmsg_type != SCM_RIGHTS) continue;
        int n_fds = (c->cmsg_len - CMSG_LEN(0)) / sizeof(int);
        memcpy(s->fds + s->count, CMSG_DATA(c), n_fds * sizeof(int));
        s->count += n_fds;
    }
    s->size += n;
    return 0;
}

static int pass_on(int to, struct stream *s, size_t ready) {
    char control[CMSG_SPACE(sizeof(int) * FDS)] = { 0 };
    int n_fds = s->count < FDS ? s->count : FDS;
    /* more descriptors than fit into one call: send them with single words first, they must not come later than their message */
    struct iovec part = { s->data, s->count > FDS ? 4 : ready };
    struct msghdr h = { .msg_iov = &part, .msg_iovlen = 1 };
    if (n_fds) {
        h.msg_control = control;
        h.msg_controllen = CMSG_SPACE(sizeof(int) * n_fds);
        struct cmsghdr *c = CMSG_FIRSTHDR(&h);
        c->cmsg_level = SOL_SOCKET; c->cmsg_type = SCM_RIGHTS; c->cmsg_len = CMSG_LEN(sizeof(int) * n_fds);
        memcpy(CMSG_DATA(c), s->fds, sizeof(int) * n_fds);
    }
    ssize_t n = sendmsg(to, &h, MSG_DONTWAIT | MSG_NOSIGNAL);
    if (n < 0) return errno == EAGAIN || errno == EINTR ? 0 : -1;
    for (int i = 0; i < n_fds; i++) close(s->fds[i]);
    s->count -= n_fds;
    memmove(s->fds, s->fds + n_fds, s->count * sizeof(int));
    s->size -= n; s->seen -= n;
    memmove(s->data, s->data + n, s->size);
    return 0;
}

/* one process per connection */
static void serve(int program, int compositor) {
    static struct stream requests, events;
    for (;;) {
        size_t out = look(&requests, 1), in = look(&events, 0);
        int room_r = requests.size <= CHUNK && requests.count <= FDS * 3, room_e = events.size <= CHUNK && events.count <= FDS * 3;
        struct pollfd p[2] = { { program, (room_r ? POLLIN : 0) | (in ? POLLOUT : 0), 0 }, { compositor, (room_e ? POLLIN : 0) | (out ? POLLOUT : 0), 0 } };
        if (poll(p, 2, -1) < 0) { if (errno == EINTR) continue; return; }
        if (p[1].revents & POLLOUT && out && pass_on(compositor, &requests, out)) return;
        if (p[0].revents & POLLOUT && in && pass_on(program, &events, in)) return;
        if (p[0].revents & POLLIN && receive(program, &requests)) return;
        if (p[1].revents & POLLIN && receive(compositor, &events)) { /* last words of the compositor, such as an error */
            in = look(&events, 0);
            if (in) pass_on(program, &events, in);
            return;
        }
        if ((p[0].revents | p[1].revents) & (POLLERR | POLLNVAL)) return;
        if (p[0].revents & POLLHUP && !(p[0].revents & POLLIN)) return;
        if (p[1].revents & POLLHUP && !(p[1].revents & POLLIN)) return;
    }
}

static int address(struct sockaddr_un *a, const char *directory, const char *name) {
    *a = (struct sockaddr_un){ .sun_family = AF_UNIX };
    int n = name[0] == '/' ? snprintf(a->sun_path, sizeof a->sun_path, "%s", name) : snprintf(a->sun_path, sizeof a->sun_path, "%s/%s", directory, name);
    return n > 0 && (size_t)n < sizeof a->sun_path ? 0 : -1;
}
static int dial(const struct sockaddr_un *a) {
    int s = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (s >= 0 && connect(s, (const struct sockaddr *)a, sizeof *a)) { close(s); return -1; }
    return s;
}

int main(int argc, char **argv) {
    if (argc < 2) { fprintf(stderr, "usage: marmota-display <program> [arguments]\n"); return 2; }
    const char *directory = getenv("XDG_RUNTIME_DIR"), *display = getenv("WAYLAND_DISPLAY");
    static char folder[80], socket_path[100], wish[100], place[100];
    struct sockaddr_un real, ours;
    int listener = -1, probe = -1;
    if (!display || !*display) display = "wayland-0";
    if (!directory || getenv("WAYLAND_SOCKET") || address(&real, directory, display) || (probe = dial(&real)) < 0) goto direct;
    close(probe);
    if ((size_t)snprintf(folder, sizeof folder, "%s/marmota-XXXXXX", directory) >= sizeof folder || !mkdtemp(folder)) goto direct;
    snprintf(socket_path, sizeof socket_path, "%s/wayland", folder);
    snprintf(wish, sizeof wish, "%s/display", folder);
    snprintf(place, sizeof place, "%s/window", folder);
    listener = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0);
    if (listener < 0 || address(&ours, "", socket_path) || bind(listener, (struct sockaddr *)&ours, sizeof ours) || listen(listener, 16)) { rmdir(folder); goto direct; }
    wish_file = wish; place_file = place;

    pid_t program = fork();
    if (program < 0) { unlink(socket_path); rmdir(folder); goto direct; }
    if (program == 0) {
        setenv("WAYLAND_DISPLAY", socket_path, 1);
        setenv("MARMOTA_FULLSCREEN_ON", wish, 1);
        setenv("MARMOTA_WINDOW_ON", place, 1);
        goto direct;
    }
    signal(SIGINT, SIG_IGN); signal(SIGPIPE, SIG_IGN);
    int status = 0;
    for (;;) {
        struct pollfd p = { listener, POLLIN, 0 };
        int ready = poll(&p, 1, 500);
        pid_t gone;
        int s, over = 0;
        while ((gone = waitpid(-1, &s, WNOHANG)) > 0) if (gone == program) { status = s; over = 1; }
        if (over) break;
        if (ready <= 0) continue;
        int client = accept4(listener, NULL, NULL, SOCK_CLOEXEC);
        if (client < 0) continue;
        if (fork() == 0) {
            prctl(PR_SET_NAME, "marmota-display");
            close(listener);
            int compositor = dial(&real);
            if (compositor >= 0) serve(client, compositor);
            _exit(0);
        }
        close(client);
    }
    unlink(socket_path); unlink(wish); unlink(place); rmdir(folder);
    return WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
direct:
    if (listener >= 0) close(listener);
    execvp(argv[1], argv + 1);
    fprintf(stderr, "%s: %s\n", argv[1], strerror(errno));
    return 127;
}
