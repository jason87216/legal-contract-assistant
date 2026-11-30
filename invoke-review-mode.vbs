Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
choice = InputBox("Choose retrieval mode:" & vbCrLf & "1 = standard" & vbCrLf & "2 = rag_demo", "Review Mode", "2")

If choice = "" Then
    WScript.Quit
End If

If choice = "1" Then
    mode = "standard"
ElseIf choice = "2" Then
    mode = "rag_demo"
Else
    MsgBox "Unsupported choice. Use 1 or 2.", vbExclamation, "Review Mode"
    WScript.Quit
End If

command = "powershell.exe -ExecutionPolicy Bypass -NoProfile -File """ & scriptDir & "\invoke-review-mode.ps1"" -RetrievalMode " & mode & " -Pause"
shell.Run command, 1, False
