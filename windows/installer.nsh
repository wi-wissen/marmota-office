; SPDX-FileCopyrightText: 2026 Marmota Office contributors
; SPDX-License-Identifier: AGPL-3.0-only
; Start menu entries for the three apps, next to the one of the suite that electron-builder makes.
; Their names are kept in the registry, so that the uninstaller removes exactly these.

; Sharp on displays with a higher resolution
!macro customHeader
  ManifestDPIAware true
!macroend

!macro marmotaEntry app id name
  CreateShortCut "$SMPROGRAMS\${name}.lnk" "$INSTDIR\${APP_EXECUTABLE_FILENAME}" "--app=${app}" "$INSTDIR\resources\apps\${app}.ico" 0 "" "" "Marmota Office"
  ClearErrors
  WinShell::SetLnkAUMI "$SMPROGRAMS\${name}.lnk" "${APP_ID}.${id}"
  WriteRegStr SHELL_CONTEXT "${INSTALL_REGISTRY_KEY}" "Menu${id}" "${name}"
!macroend

!macro customInstall
  ${if} $LANGUAGE == 1031
    !insertmacro marmotaEntry documents Documents "Texte"
    !insertmacro marmotaEntry spreadsheets Spreadsheets "Tabellen"
    !insertmacro marmotaEntry presentations Presentations "Präsentationen"
  ${elseif} $LANGUAGE == 1036
    !insertmacro marmotaEntry documents Documents "Documents"
    !insertmacro marmotaEntry spreadsheets Spreadsheets "Classeurs"
    !insertmacro marmotaEntry presentations Presentations "Présentations"
  ${else}
    !insertmacro marmotaEntry documents Documents "Documents"
    !insertmacro marmotaEntry spreadsheets Spreadsheets "Spreadsheets"
    !insertmacro marmotaEntry presentations Presentations "Presentations"
  ${endIf}
!macroend

!macro marmotaRemove id
  ReadRegStr $R1 SHELL_CONTEXT "${INSTALL_REGISTRY_KEY}" "Menu${id}"
  ${ifNot} $R1 == ""
    ${ifNot} ${isUpdated} ; an update keeps what is pinned to the taskbar
      WinShell::UninstShortcut "$SMPROGRAMS\$R1.lnk"
      WinShell::UninstAppUserModelId "${APP_ID}.${id}"
    ${endIf}
    Delete "$SMPROGRAMS\$R1.lnk"
  ${endIf}
!macroend

!macro customUnInstall
  !insertmacro marmotaRemove Documents
  !insertmacro marmotaRemove Spreadsheets
  !insertmacro marmotaRemove Presentations
!macroend
