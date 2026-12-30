Unicode true
RequestExecutionLevel user
!include "MUI2.nsh"
!include "x64.nsh"
Name "Track Radio"
OutFile "TrackRadio-1.0.1-x64.exe"
InstallDir "$LOCALAPPDATA\Programs\TrackRadio"
SetCompressor /SOLID lzma
VIProductVersion "1.0.1.0"
VIAddVersionKey "ProductName" "Track Radio"
VIAddVersionKey "FileDescription" "Track Radio Setup"
VIAddVersionKey "FileVersion" "1.0.1"
VIAddVersionKey "LegalCopyright" "Track Radio • GPL-2.0-or-later"
!define MUI_WELCOMEPAGE_TITLE "Track Radio для Windows"
!define MUI_WELCOMEPAGE_TEXT "В меню файлов MP3, FLAC, M4A и AAC появится команда «Создать радио из этого трека».$\r$\n$\r$\nПри выборе команды программа отправит в YouTube Music имя исполнителя и название трека из тегов или имени файла. Аудиофайл останется на вашем устройстве.$\r$\n$\r$\nПлейлист откроется в браузере по умолчанию. Установка только для текущего пользователя."
!insertmacro MUI_PAGE_WELCOME
!insertmacro MUI_PAGE_INSTFILES
!define MUI_FINISHPAGE_TITLE "Track Radio установлен"
!define MUI_FINISHPAGE_TEXT "Щёлкните правой кнопкой мыши по треку в Проводнике и выберите «Создать радио из этого трека».$\r$\n$\r$\nЕсли тегов нет, используйте имя файла «Исполнитель - Название». Для работы нужен доступ к YouTube Music."
!insertmacro MUI_PAGE_FINISH
!insertmacro MUI_UNPAGE_CONFIRM
!insertmacro MUI_UNPAGE_INSTFILES
!insertmacro MUI_LANGUAGE "Russian"
!define BASE "Software\Classes\SystemFileAssociations"
!define ARP "Software\Microsoft\Windows\CurrentVersion\Uninstall\TrackRadio"
!macro register EXT
 WriteRegStr HKCU "${BASE}\.${EXT}\shell\TrackRadio" "" "Создать радио из этого трека"
 WriteRegStr HKCU "${BASE}\.${EXT}\shell\TrackRadio" "Icon" "$INSTDIR\TrackRadio.ico,0"
 WriteRegStr HKCU "${BASE}\.${EXT}\shell\TrackRadio" "MultiSelectModel" "Single"
 WriteRegStr HKCU "${BASE}\.${EXT}\shell\TrackRadio\command" "" '"$INSTDIR\pythonw.exe" -I -B "$INSTDIR\radio.py" "%1"'
!macroend
Function .onInit
 ${IfNot} ${RunningX64}
 MessageBox MB_ICONSTOP "Нужна 64-разрядная версия Windows."
 Abort
 ${EndIf}
FunctionEnd
Section
 SetRegView 64
 StrCpy $INSTDIR "$LOCALAPPDATA\Programs\TrackRadio"
 SetOutPath "$INSTDIR"
 File /r "app\*"
 WriteUninstaller "$INSTDIR\Uninstall.exe"
 !insertmacro register mp3
 !insertmacro register flac
 !insertmacro register m4a
 !insertmacro register aac
 WriteRegStr HKCU "${ARP}" "DisplayName" "Track Radio"
 WriteRegStr HKCU "${ARP}" "DisplayVersion" "1.0.1"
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
 !include "remove.nsh"
 Delete "$INSTDIR\Uninstall.exe"
 RMDir "$INSTDIR"
 System::Call 'shell32::SHChangeNotify(i 0x08000000, i 0, p 0, p 0)'
SectionEnd
