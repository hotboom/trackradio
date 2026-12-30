Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "x64.nsh"
Name "Track Radio"
OutFile "TrackRadio-1.0.3-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\TrackRadio"
SetCompressor /SOLID lzma
VIProductVersion "1.0.3.0"
VIAddVersionKey "ProductName" "Track Radio"
VIAddVersionKey "FileDescription" "Track Radio Setup"
VIAddVersionKey "FileVersion" "1.0.3"
VIAddVersionKey "LegalCopyright" "Track Radio • GPL-2.0-or-later"
!define MUI_LANGDLL_REGISTRY_ROOT "HKCU"
!define MUI_LANGDLL_REGISTRY_KEY "Software\TrackRadio"
!define MUI_LANGDLL_REGISTRY_VALUENAME "InstallerLanguage"
!define MUI_LANGDLL_ALWAYSSHOW
!define MUI_WELCOMEPAGE_TITLE "$(WelcomeTitle)"
!define MUI_WELCOMEPAGE_TEXT "$(WelcomeText)"
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "$(FinishTitle)"
!define MUI_FINISHPAGE_TEXT "$(FinishText)"
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "English"
!insertmacro MUI_LANGUAGE "Russian"
!insertmacro MUI_RESERVEFILE_LANGDLL
LangString WelcomeTitle ${LANG_ENGLISH} "Track Radio for Windows"
LangString WelcomeTitle ${LANG_RUSSIAN} "Track Radio для Windows"
LangString WelcomeText ${LANG_ENGLISH} "Adds a 'Create radio from this track' command to the context menu of MP3, FLAC, M4A and AAC files.$\r$\n$\r$\nThe command sends the artist and track title from tags or the filename to YouTube Music. The audio file stays on your device.$\r$\n$\r$\nThe playlist opens in your default browser. Installs for the current user only."
LangString WelcomeText ${LANG_RUSSIAN} "В меню файлов MP3, FLAC, M4A и AAC появится команда «Создать радио из этого трека».$\r$\n$\r$\nПри выборе команды программа отправит в YouTube Music имя исполнителя и название трека из тегов или имени файла. Аудиофайл останется на вашем устройстве.$\r$\n$\r$\nПлейлист откроется в браузере по умолчанию. Установка только для текущего пользователя."
LangString FinishTitle ${LANG_ENGLISH} "Track Radio is installed"
LangString FinishTitle ${LANG_RUSSIAN} "Track Radio установлен"
LangString FinishText ${LANG_ENGLISH} "Right-click a track in File Explorer and choose 'Create radio from this track'.$\r$\n$\r$\nIf tags are missing, use an 'Artist - Title' filename. Access to YouTube Music is required."
LangString FinishText ${LANG_RUSSIAN} "Щёлкните правой кнопкой мыши по треку в Проводнике и выберите «Создать радио из этого трека».$\r$\n$\r$\nЕсли тегов нет, используйте имя файла «Исполнитель - Название». Для работы нужен доступ к YouTube Music."
LangString RadioCommand ${LANG_ENGLISH} "Create radio from this track"
LangString RadioCommand ${LANG_RUSSIAN} "Создать радио из этого трека"
LangString RequiresX64 ${LANG_ENGLISH} "A 64-bit version of Windows is required."
LangString RequiresX64 ${LANG_RUSSIAN} "Нужна 64-разрядная версия Windows."
!define BASE "Software\Classes\SystemFileAssociations"
!define ARP "Software\Microsoft\Windows\CurrentVersion\Uninstall\TrackRadio"
!macro register EXT
 WriteRegStr HKCU "${BASE}\.${EXT}\shell\TrackRadio" "" "$(RadioCommand)"
 WriteRegStr HKCU "${BASE}\.${EXT}\shell\TrackRadio" "Icon" "$INSTDIR\TrackRadio.ico,0"
 WriteRegStr HKCU "${BASE}\.${EXT}\shell\TrackRadio" "MultiSelectModel" "Single"
 WriteRegStr HKCU "${BASE}\.${EXT}\shell\TrackRadio\command" "" '"$INSTDIR\pythonw.exe" -I -B "$INSTDIR\radio.py" "%1"'
!macroend
Function .onInit
 !insertmacro MUI_LANGDLL_DISPLAY
 ${IfNot} ${RunningX64}
 MessageBox MB_ICONSTOP "$(RequiresX64)"
 Abort
 ${EndIf}
FunctionEnd
Function un.onInit
 !insertmacro MUI_UNGETLANGUAGE
FunctionEnd
Section
 SetRegView 64
 StrCpy $INSTDIR "$LOCALAPPDATA\Programs\TrackRadio"
 SetOutPath "$INSTDIR"
 File /r "app\*"
 FileOpen $0 "$INSTDIR\language.txt" w
 ${If} $LANGUAGE == ${LANG_RUSSIAN}
 FileWrite $0 "ru"
 ${Else}
 FileWrite $0 "en"
 ${EndIf}
 FileClose $0
 WriteUninstaller "$INSTDIR\Uninstall.exe"
 !insertmacro register mp3
 !insertmacro register flac
 !insertmacro register m4a
 !insertmacro register aac
 WriteRegStr HKCU "${ARP}" "DisplayName" "Track Radio"
 WriteRegStr HKCU "${ARP}" "DisplayVersion" "1.0.3"
 WriteRegStr HKCU "${ARP}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
 WriteRegDWORD HKCU "${ARP}" "NoModify" 1
 WriteRegDWORD HKCU "${ARP}" "NoRepair" 1
 System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd
Section "Uninstall"
 SetRegView 64
 DeleteRegKey HKCU "${BASE}\.mp3\shell\TrackRadio"
 DeleteRegKey HKCU "${BASE}\.m4a\shell\TrackRadio"
 DeleteRegKey HKCU "${BASE}\.flac\shell\TrackRadio"
 DeleteRegKey HKCU "${BASE}\.aac\shell\TrackRadio"
 DeleteRegKey HKCU "${ARP}"
 DeleteRegKey HKCU "Software\TrackRadio"
 !include "remove.nsh"
 Delete "$INSTDIR\language.txt"
 Delete "$INSTDIR\Uninstall.exe"
 RMDir "$INSTDIR"
 System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd
