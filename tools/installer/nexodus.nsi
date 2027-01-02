; The installer of Nexodus. Build it with build_installer.bat.
;
; It puts Launcher.exe in the player's own folder, lets it download the game while
; pictures go by, and makes the icons. Windows can uninstall it again.
; Needs from the command line: OUT, LAUNCHER, ICON, PICTURES, SLIDES, GAME_MB.

Unicode true
!ifdef WIN64 ; the same as Launcher.exe; build_installer.py asks for it where NSIS can
  Target amd64-unicode
  !define STARTUPINFO_SIZE 104
!else
  !define STARTUPINFO_SIZE 68
!endif
!include LogicLib.nsh
!include nsDialogs.nsh
!include WinMessages.nsh
!include FileFunc.nsh

!define NAME "Nexodus"
!define VERSION "1.0.0"
!define UNINSTALL_KEY "Software\Microsoft\Windows\CurrentVersion\Uninstall\${NAME}"
; The window in pixels: a picture on top, words and buttons under it.
!define WIDE 700
!define PICTURE 394
!define PAGE 466
!define HIGH 514
!define DARK 0x17100B
!define GOLD 0xECBE68
!define CREAM 0xE8DABE
!define SLIDE_STEPS 18 ; quarters of a second that each picture stays

Name "${NAME}"
Caption "${NAME} Setup"
OutFile "${OUT}"
Icon "${ICON}"
UninstallIcon "${ICON}"
RequestExecutionLevel user ; no password: everything is the player's own
InstallDir "$LOCALAPPDATA\Programs\${NAME}"
InstallDirRegKey HKCU "Software\${NAME}" "Folder"
SetCompressor lzma
XPStyle on
ShowInstDetails nevershow
ShowUninstDetails nevershow
AutoCloseWindow true
BrandingText " "
VIProductVersion "${VERSION}.0"
VIAddVersionKey "ProductName" "${NAME}"
VIAddVersionKey "FileDescription" "${NAME} Setup"
VIAddVersionKey "FileVersion" "${VERSION}"
VIAddVersionKey "ProductVersion" "${VERSION}"
VIAddVersionKey "LegalCopyright" "Cyrus Cavero"

Var Dialog
Var Image
Var Bitmap
Var PathLabel
Var Check
Var WantIcon
Var WantPlay
Var Bar
Var Words
Var Slide
Var Steps
Var GotGame

Page custom WelcomePage WelcomeLeave
Page instfiles "" ShowInstall
Page custom FinishPage FinishLeave
UninstPage uninstConfirm
UninstPage instfiles

UninstallText "This removes ${NAME} from your computer. Your saved farm is kept, so you can go on if you install it again."

ReserveFile /plugin nsDialogs.dll
ReserveFile /plugin System.dll

!macro Place WINDOW X Y W H
  System::Call 'user32::SetWindowPos(p ${WINDOW}, p 0, i ${X}, i ${Y}, i ${W}, i ${H}, i 0x14)'
!macroend

!macro PlaceButton ID X
  GetDlgItem $0 $HWNDPARENT ${ID}
  !insertmacro Place $0 ${X} 474 96 28
!macroend

!macro HideChild PARENT ID
  GetDlgItem $0 ${PARENT} ${ID}
  ShowWindow $0 ${SW_HIDE}
!macroend

; Show picture number N in the control $Image.
!macro ShowPicture N
  System::Call 'user32::LoadImage(p 0, t "$PLUGINSDIR\${N}.bmp", i 0, i ${WIDE}, i ${PICTURE}, i 0x10) p.r0'
  SendMessage $Image ${STM_SETIMAGE} 0 $0 $1
  ${If} $Bitmap P<> 0
    System::Call 'gdi32::DeleteObject(p $Bitmap)'
  ${EndIf}
  StrCpy $Bitmap $0
!macroend

Function .onInit
  InitPluginsDir
  File "/oname=$PLUGINSDIR\1.bmp" "${PICTURES}\1.bmp"
  !define /redef N 2
  !macro PackPicture
    !if ${N} <= ${SLIDES}
      File "/oname=$PLUGINSDIR\${N}.bmp" "${PICTURES}\${N}.bmp"
      !define /redef /math N ${N} + 1
    !endif
  !macroend
  !insertmacro PackPicture
  !insertmacro PackPicture
  !insertmacro PackPicture
  !insertmacro PackPicture
  !insertmacro PackPicture
  !insertmacro PackPicture
  !insertmacro PackPicture
  !insertmacro PackPicture
  StrCpy $WantIcon 1
  StrCpy $WantPlay 1
  StrCpy $Bitmap 0
  StrCpy $GotGame 0
FunctionEnd

Function .onGUIInit
  ; Make the window as large as the pictures, in the middle of the screen.
  System::Call '*(i, i, i, i) p.r9'
  System::Call 'user32::GetWindowRect(p $HWNDPARENT, p r9)'
  System::Call '*$9(i.r1, i.r2, i.r3, i.r4)'
  System::Call 'user32::GetClientRect(p $HWNDPARENT, p r9)'
  System::Call '*$9(i, i, i.r5, i.r6)'
  System::Free $9
  IntOp $7 $3 - $1
  IntOp $7 $7 - $5
  IntOp $7 $7 + ${WIDE}
  IntOp $8 $4 - $2
  IntOp $8 $8 - $6
  IntOp $8 $8 + ${HIGH}
  System::Call 'user32::GetSystemMetrics(i 0) i.r1'
  System::Call 'user32::GetSystemMetrics(i 1) i.r2'
  IntOp $1 $1 - $7
  IntOp $1 $1 / 2
  IntOp $2 $2 - $8
  IntOp $2 $2 / 2
  !insertmacro Place $HWNDPARENT $1 $2 $7 $8
  SetCtlColors $HWNDPARENT ${CREAM} ${DARK}
  !insertmacro HideChild $HWNDPARENT 1028
  !insertmacro HideChild $HWNDPARENT 1256
  !insertmacro HideChild $HWNDPARENT 1035
  !insertmacro HideChild $HWNDPARENT 3
  GetDlgItem $0 $HWNDPARENT 1018
  !insertmacro Place $0 0 0 ${WIDE} ${PAGE}
  !insertmacro PlaceButton 1 482
  !insertmacro PlaceButton 2 586
FunctionEnd

; A page with a picture on top.
!macro NewPage N
  nsDialogs::Create 1018
  Pop $Dialog
  SetCtlColors $Dialog ${CREAM} ${DARK}
  !insertmacro Place $Dialog 0 0 ${WIDE} ${PAGE}
  !insertmacro HideChild $HWNDPARENT 3
  ${NSD_CreateBitmap} 0 0 ${WIDE} ${PICTURE} ""
  Pop $Image
  StrCpy $Bitmap 0
  !insertmacro ShowPicture ${N}
!macroend

!macro Text RESULT X Y W H WORDS COLOR
  ${NSD_CreateLabel} ${X} ${Y} ${W} ${H} "${WORDS}"
  Pop ${RESULT}
  SetCtlColors ${RESULT} ${COLOR} ${DARK}
  SendMessage ${RESULT} ${WM_SETFONT} $9 1
!macroend

!macro CheckBox X Y W WORDS STATE
  ${NSD_CreateCheckbox} ${X} ${Y} ${W} 22 "${WORDS}"
  Pop $Check
  System::Call 'uxtheme::SetWindowTheme(p $Check, w " ", w " ")' ; so that it takes our colors
  SetCtlColors $Check ${CREAM} ${DARK}
  SendMessage $Check ${WM_SETFONT} $9 1
  ${NSD_SetState} $Check ${STATE}
!macroend

Function WelcomePage
  CreateFont $9 "Segoe UI" 9
  !insertmacro NewPage 1
  !insertmacro Text $0 22 406 110 20 "Install folder:" ${GOLD}
  !insertmacro Text $PathLabel 118 406 440 20 "$INSTDIR" ${CREAM}
  ${NSD_CreateButton} 586 401 96 26 "Change..."
  Pop $0
  SendMessage $0 ${WM_SETFONT} $9 1
  ${NSD_OnClick} $0 ChangeFolder
  !insertmacro CheckBox 22 434 300 "Put an icon on the desktop" $WantIcon
  GetDlgItem $0 $HWNDPARENT 1
  SendMessage $0 ${WM_SETTEXT} 0 "STR:Install"
  nsDialogs::Show
FunctionEnd

Function ChangeFolder
  nsDialogs::SelectFolderDialog "Where should ${NAME} go?" "$INSTDIR"
  Pop $0
  ${If} $0 == error
    Return
  ${EndIf}
  ; Always a folder of its own, never straight into one with other things in it.
  ${GetFileName} $0 $1
  ${If} $1 != "${NAME}"
    StrCpy $1 $0 1 -1
    ${If} $1 == "\"
      StrCpy $0 $0 -1
    ${EndIf}
    StrCpy $0 "$0\${NAME}"
  ${EndIf}
  StrCpy $INSTDIR $0
  ${NSD_SetText} $PathLabel $INSTDIR
FunctionEnd

Function WelcomeLeave
  ${NSD_GetState} $Check $WantIcon
  ; The launcher updates the game in its own folder, so it must be able to write there.
  ClearErrors
  CreateDirectory "$INSTDIR"
  FileOpen $0 "$INSTDIR\try.tmp" w
  ${If} ${Errors}
    MessageBox MB_OK|MB_ICONEXCLAMATION "Windows does not let ${NAME} write in this folder:$\r$\n$\r$\n$INSTDIR$\r$\n$\r$\nPlease choose another one."
    Abort
  ${EndIf}
  FileClose $0
  Delete "$INSTDIR\try.tmp"
FunctionEnd

Function ShowInstall
  CreateFont $9 "Segoe UI" 9
  FindWindow $Dialog "#32770" "" $HWNDPARENT
  !insertmacro Place $Dialog 0 0 ${WIDE} ${PAGE}
  SetCtlColors $Dialog ${CREAM} ${DARK}
  !insertmacro HideChild $Dialog 1004
  !insertmacro HideChild $Dialog 1016
  !insertmacro Place $0 0 ${PAGE} 0 0
  !insertmacro HideChild $Dialog 1027
  !insertmacro HideChild $HWNDPARENT 1
  !insertmacro HideChild $HWNDPARENT 2
  !insertmacro HideChild $HWNDPARENT 3
  GetDlgItem $Words $Dialog 1006
  !insertmacro Place $Words 22 406 656 20
  SetCtlColors $Words ${CREAM} ${DARK}
  SendMessage $Words ${WM_SETFONT} $9 1
  ; The picture, and a bar of our own: the one of NSIS cannot follow a download.
  System::Call 'user32::CreateWindowEx(i 0, t "STATIC", t "", i 0x5000000E, i 0, i 0, i ${WIDE}, i ${PICTURE}, p $Dialog, p 0, p 0, p 0) p.r0'
  StrCpy $Image $0
  System::Call 'user32::CreateWindowEx(i 0, t "msctls_progress32", t "", i 0x50000001, i 22, i 434, i 656, i 16, p $Dialog, p 0, p 0, p 0) p.r0'
  StrCpy $Bar $0
  System::Call 'uxtheme::SetWindowTheme(p $Bar, w " ", w " ")'
  SendMessage $Bar 0x409 0 0x3C96D2 ; gold
  SendMessage $Bar 0x2001 0 0x1E2A38 ; dark wood
  SendMessage $Bar ${PBM_SETRANGE32} 0 100
  StrCpy $Bitmap 0
  StrCpy $Slide 2
  StrCpy $Steps 0
  !insertmacro ShowPicture $Slide
FunctionEnd

; Called four times a second: the next picture when it is time.
Function NextSlide
  IfSilent done
  IntOp $Steps $Steps + 1
  ${If} $Steps >= ${SLIDE_STEPS}
    StrCpy $Steps 0
    IntOp $Slide $Slide + 1
    ${If} $Slide >= ${SLIDES}
      StrCpy $Slide 2
    ${EndIf}
    !insertmacro ShowPicture $Slide
  ${EndIf}
  done:
FunctionEnd

!macro Say WORDS
  SetDetailsPrint textonly
  DetailPrint "${WORDS}"
  SetDetailsPrint none
!macroend

Section
  SetDetailsPrint none
  !insertmacro Say "Installing ${NAME}..."
  SetOutPath "$INSTDIR"
  File "/oname=Launcher.exe" "${LAUNCHER}"
  SendMessage $Bar ${PBM_SETPOS} 8 0

  CreateShortcut "$SMPROGRAMS\${NAME}.lnk" "$INSTDIR\Launcher.exe"
  ${If} $WantIcon == 1
    CreateShortcut "$DESKTOP\${NAME}.lnk" "$INSTDIR\Launcher.exe"
  ${EndIf}

  WriteUninstaller "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\${NAME}" "Folder" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayName" "${NAME}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayIcon" "$INSTDIR\Launcher.exe"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "DisplayVersion" "${VERSION}"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "Publisher" "Cyrus Cavero"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "URLInfoAbout" "https://github.com/Cryuis/diablo_project"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "InstallLocation" "$INSTDIR"
  WriteRegStr HKCU "${UNINSTALL_KEY}" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "${UNINSTALL_KEY}" "QuietUninstallString" '"$INSTDIR\Uninstall.exe" /S'
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoModify" 1
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "NoRepair" 1

  Call DownloadGame

  ${GetSize} "$INSTDIR" "/S=0K" $0 $1 $2
  IntFmt $0 "0x%08X" $0
  WriteRegDWORD HKCU "${UNINSTALL_KEY}" "EstimatedSize" "$0"
  SendMessage $Bar ${PBM_SETPOS} 100 0
  !insertmacro Say "Done."
SectionEnd

; The launcher fetches the game without a window of its own. Meanwhile we watch.
Function DownloadGame
  !insertmacro Say "Looking for the newest version..."
  System::Alloc ${STARTUPINFO_SIZE} ; all zero but its own size
  Pop $1
  System::Call '*$1(i ${STARTUPINFO_SIZE})'
  System::Alloc 24
  Pop $2
  StrCpy $7 '"$INSTDIR\Launcher.exe" --no-gui'
  System::Call 'kernel32::CreateProcess(p 0, t r7, p 0, p 0, i 0, i 0, p 0, p 0, p r1, p r2) i.r0'
  ${If} $0 = 0
    System::Free $1
    System::Free $2
    Return
  ${EndIf}
  System::Call '*$2(p.r3, p.r4)'
  System::Free $1
  System::Free $2
  ${Do}
    System::Call 'kernel32::WaitForSingleObject(p r3, i 250) i.r0'
    ${If} $0 <> 258
      ${ExitDo}
    ${EndIf}
    Call NextSlide
    ${If} ${FileExists} "$INSTDIR\updates\files\*.py"
      !insertmacro Say "Unpacking the game..."
      SendMessage $Bar ${PBM_SETPOS} 94 0
    ${ElseIf} ${FileExists} "$INSTDIR\updates\game.zip"
      ; Opened only to ask its size, so that the launcher can go on writing.
      System::Call 'kernel32::CreateFile(t "$INSTDIR\updates\game.zip", i 0, i 7, p 0, i 3, i 0, p 0) p.r5'
      ${If} $5 P<> -1
        System::Call 'kernel32::GetFileSize(p r5, p 0) i.r6'
        System::Call 'kernel32::CloseHandle(p r5)'
        IntOp $6 $6 / 1048576
        !insertmacro Say "Downloading the game: $6 MB"
        IntOp $6 $6 * 82
        IntOp $6 $6 / ${GAME_MB}
        IntOp $6 $6 + 8
        ${If} $6 > 90
          StrCpy $6 90
        ${EndIf}
        SendMessage $Bar ${PBM_SETPOS} $6 0
      ${EndIf}
    ${EndIf}
  ${Loop}
  System::Call 'kernel32::GetExitCodeProcess(p r3, *i .r0)'
  System::Call 'kernel32::CloseHandle(p r3)'
  System::Call 'kernel32::CloseHandle(p r4)'
  ${If} $0 = 0
  ${AndIf} ${FileExists} "$INSTDIR\game\main.py"
    StrCpy $GotGame 1
  ${EndIf}
FunctionEnd

Function FinishPage
  CreateFont $9 "Segoe UI" 9
  !insertmacro NewPage ${SLIDES}
  ${If} $GotGame = 1
    !insertmacro Text $0 22 406 656 20 "Nexodus is installed and ready to play." ${GOLD}
  ${Else}
    !insertmacro Text $0 22 406 656 20 "Nexodus is installed. Without internet the game could not be downloaded yet: open it once you are online." ${GOLD}
  ${EndIf}
  !insertmacro CheckBox 22 434 300 "Play now" $WantPlay
  GetDlgItem $0 $HWNDPARENT 1
  SendMessage $0 ${WM_SETTEXT} 0 "STR:Finish"
  !insertmacro HideChild $HWNDPARENT 2
  !insertmacro PlaceButton 1 586
  ShowWindow $0 ${SW_SHOW}
  System::Call 'user32::BringWindowToTop(p r0)'
  System::Call 'user32::InvalidateRect(p r0, p 0, i 1)'
  nsDialogs::Show
FunctionEnd

Function FinishLeave
  ${NSD_GetState} $Check $WantPlay
  ${If} $WantPlay == 1
    SetOutPath "$INSTDIR"
    Exec '"$INSTDIR\Launcher.exe"'
  ${EndIf}
FunctionEnd

Section "Uninstall"
  ; Only what was put here. Saved farms are in $APPDATA\Nexodus and stay.
  Delete "$INSTDIR\Launcher.exe"
  ${If} ${FileExists} "$INSTDIR\Launcher.exe"
    MessageBox MB_OK|MB_ICONEXCLAMATION "${NAME} is still open. Close it, then uninstall again." /SD IDOK
    Abort
  ${EndIf}
  RMDir /r "$INSTDIR\game"
  RMDir /r "$INSTDIR\updates"
  Delete "$INSTDIR\game_version.json"
  Delete "$INSTDIR\launcher_settings.json"
  Delete "$INSTDIR\error.log"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  Delete "$SMPROGRAMS\${NAME}.lnk"
  Delete "$DESKTOP\${NAME}.lnk"
  DeleteRegKey HKCU "${UNINSTALL_KEY}"
  DeleteRegKey HKCU "Software\${NAME}"
SectionEnd
