; Preserve %APPDATA%\LunaAI across upgrades. Offer data removal only on uninstall.
!macro NSIS_HOOK_PREINSTALL
  ; Keep existing user data in place during upgrades.
!macroend

!macro NSIS_HOOK_POSTINSTALL
  CreateShortCut "$DESKTOP\Luna AI.lnk" "$INSTDIR\Luna AI.exe"
  CreateDirectory "$SMPROGRAMS\Luna AI"
  CreateShortCut "$SMPROGRAMS\Luna AI\Luna AI.lnk" "$INSTDIR\Luna AI.exe"
!macroend

!macro NSIS_HOOK_PREUNINSTALL
  nsExec::Exec 'taskkill /IM luna-backend.exe /F'
  nsExec::Exec 'taskkill /IM "Luna AI.exe" /F'
!macroend

!macro NSIS_HOOK_POSTUNINSTALL
  MessageBox MB_YESNO "Remove Luna AI user data in $APPDATA\LunaAI as well?" IDNO keep_data
    RMDir /r "$APPDATA\LunaAI"
  keep_data:
!macroend
