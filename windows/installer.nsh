; SPDX-FileCopyrightText: 2026 Marmota Office contributors
; SPDX-License-Identifier: AGPL-3.0-only
; Start menu entries for the three apps, next to the one of the suite that electron-builder makes.
; Their names are kept in the registry, so that the uninstaller removes exactly these.

; Sharp on displays with a higher resolution
!macro customHeader
  ManifestDPIAware true
!macroend

; With Marmota Office already there: say so, name both versions, and update it where it is, without asking again
; for whom to install.
!ifndef BUILD_UNINSTALLER
  Var marmotaOld
  Var marmotaTitle
  Var marmotaText

  !macro customWelcomePage
    !define MUI_PAGE_CUSTOMFUNCTION_PRE marmotaUpdatePage
    !define MUI_WELCOMEPAGE_TITLE "$marmotaTitle"
    !define MUI_WELCOMEPAGE_TEXT "$marmotaText"
    !insertmacro MUI_PAGE_WELCOME

    Function marmotaUpdatePage
      ${if} ${UAC_IsInnerInstance} ; asked before the rights of the administrator
      ${orIf} ${isUpdated}
        Abort
      ${endIf}
      StrCpy $marmotaOld ""
      ${if} $hasPerUserInstallation == "1"
        ReadRegStr $marmotaOld HKCU "${UNINSTALL_REGISTRY_KEY}" DisplayVersion
      ${elseIf} $hasPerMachineInstallation == "1"
        ReadRegStr $marmotaOld HKLM "${UNINSTALL_REGISTRY_KEY}" DisplayVersion
      ${endIf}
      ${if} $marmotaOld == ""
        Abort
      ${endIf}
      ${if} $LANGUAGE == 1031
        StrCpy $marmotaTitle "Marmota Office aktualisieren"
        StrCpy $marmotaText "Auf diesem Computer ist Marmota Office $marmotaOld installiert.$\r$\n$\r$\nMit „Weiter“ wird es auf Version ${VERSION} aktualisiert. Einstellungen und Dokumente bleiben erhalten.$\r$\n$\r$\nBitte vorher offene Dokumente speichern und Marmota Office schließen."
      ${elseif} $LANGUAGE == 1036
        StrCpy $marmotaTitle "Mettre à jour Marmota Office"
        StrCpy $marmotaText "Marmota Office $marmotaOld est installé sur cet ordinateur.$\r$\n$\r$\n« Suivant » le met à jour vers la version ${VERSION}. Les paramètres et les documents sont conservés.$\r$\n$\r$\nEnregistrez d’abord les documents ouverts et fermez Marmota Office."
      ${else}
        StrCpy $marmotaTitle "Update Marmota Office"
        StrCpy $marmotaText "Marmota Office $marmotaOld is installed on this computer.$\r$\n$\r$\n“Next” updates it to version ${VERSION}. Settings and documents are kept.$\r$\n$\r$\nPlease save open documents and close Marmota Office first."
      ${endIf}
    FunctionEnd
  !macroend
!endif

!macro customInstallMode
  !ifndef BUILD_UNINSTALLER
    ${if} $hasPerUserInstallation == "1"
      StrCpy $isForceCurrentInstall "1"
    ${elseIf} $hasPerMachineInstallation == "1"
      StrCpy $isForceMachineInstall "1"
    ${endIf}
  !endif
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
  ${ifNot} ${isUpdated} ; the option to start with the computer, see login-start.cjs
    DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Run" "${APP_ID}"
    DeleteRegValue HKCU "Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run" "${APP_ID}"
  ${endIf}
!macroend
