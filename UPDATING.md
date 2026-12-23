# Updating ElixirOffice and Electron

Once a day, [Look for updates](.github/workflows/updates.yml) compares `upstream.json` with the newest ElixirOffice release that has a desktop app, and with the newest patch version of the Electron major version it uses. If something is new, it pushes a branch `update/…`, builds it for Linux and Windows, starts it ([check-app.mjs](scripts/check-app.mjs)) and opens an issue with the label `update`. Publishing stays a decision of a person.

## The issue says "Builds and starts"

1. Read the release notes. ElixirOffice may have fixed or built something that one of our patches does too; then drop the patch.
2. Try the build of the branch: ribbon, both themes, slide show with Presenter View, printing, saving. Compare with the current version.
3. Merge the branch into `main`, raise `version` and `build` in `version.json` (`build` always goes up), push, and run the workflow *Release*. A version with a suffix such as `-rc.23` becomes a pre-release; its number is the build number.
4. Set `site/config.json` to the version once it is published, close the issue and delete the branch. FlatPark learns of the release by itself.

## The issue says "Needs work"

Usually a patch no longer applies. For each of `web-apps` and `product`, with the *old* and the *new* commit from `upstream.json`:

```bash
git clone <repository> web-apps && cd web-apps
git switch -c marmota <old commit>
git am --3way ../marmota-office/patches/web-apps/*.patch
git rebase --onto <new commit> <old commit> marmota
```

Solve the conflicts, keep what the patch wants and take over what ElixirOffice changed. Then write the patches back and build:

```bash
scripts/export-patches.sh <web-apps checkout> <product checkout>
scripts/build.sh prepare && LINUX_TARGETS=dir scripts/build.sh package linux
xvfb-run -a -s '-screen 0 1500x900x24' node scripts/check-app.mjs work/app/dist/linux-unpacked/marmota-office pictures
```

`check-app.mjs` needs `playwright-core`. The styles of ElixirOffice are in the product repository (`branding/web-apps/theme`), not in web-apps.

## Electron

`upstream.json` may have an entry `"electron": { "version": "…" }`. It replaces the version ElixirOffice was built with, and goes away as soon as ElixirOffice has the same or a newer one. We stay in its major version, because a new one can change how windows behave.
