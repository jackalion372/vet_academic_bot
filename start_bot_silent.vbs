Set WshShell = CreateObject("WScript.Shell")
strPath = WshShell.CurrentDirectory & "\run_bot.bat"
WshShell.Run "cmd /c """ & strPath & """", 0, False
