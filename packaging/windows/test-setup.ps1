# Run in a clean interactive Windows account. This test actually installs Aorta.
param([Parameter(Mandatory)][string]$Setup)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$exe = (Resolve-Path -LiteralPath $Setup).Path
$homeFolder = Join-Path $env:LOCALAPPDATA 'Programs\Aorta'
$editor = Join-Path $homeFolder 'bin\aorta.exe'
$icon = Join-Path $homeFolder 'bin\assets\aorta-128.png'
$registration = 'HKCU:\Software\GridShift-Software\Aorta\Installer'
$startLink = Join-Path ([Environment]::GetFolderPath('Programs')) 'Aorta.lnk'
$desktopLink = Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'Aorta.lnk'

function Assert-AortaAbsent {
    foreach ($path in $homeFolder, $registration, $startLink, $desktopLink) {
        if (Test-Path -LiteralPath $path) { throw "Unexpected existing item at $path" }
    }
    if (Get-Process -Name aorta -ErrorAction SilentlyContinue) { throw 'Aorta is running' }
}

function Start-AortaSetup {
    $script:wizard = Start-Process -FilePath $exe -WindowStyle Hidden -PassThru
    $until = [DateTime]::UtcNow.AddSeconds(20)
    do {
        Start-Sleep -Milliseconds 100
        $wizard.Refresh()
        if ($wizard.HasExited -or [DateTime]::UtcNow -gt $until) { throw 'Setup did not open' }
    } while ($wizard.MainWindowHandle -eq [IntPtr]::Zero)
    $script:window = [System.Windows.Automation.AutomationElement]::FromHandle($wizard.MainWindowHandle)
}

function Invoke-AortaControl([string]$Label) {
    $until = [DateTime]::UtcNow.AddSeconds(60)
    do {
        Start-Sleep -Milliseconds 200
        $items = $window.FindAll([System.Windows.Automation.TreeScope]::Descendants,
            [System.Windows.Automation.Condition]::TrueCondition)
        foreach ($item in $items) {
            if ($item.Current.Name -ne $Label) { continue }
            switch ($item.Current.ControlType.ProgrammaticName) {
                'ControlType.CheckBox' {
                    $item.GetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern).Toggle()
                    return
                }
                'ControlType.Button' {
                    $item.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern).Invoke()
                    return
                }
            }
        }
        $page = ($items | ForEach-Object { $_.Current.Name }) -join ' '
        if ($page -match 'Setup needs attention') { throw $page }
    } while ([DateTime]::UtcNow -lt $until)
    throw "Missing $Label in $page"
}

function Wait-AortaSetup {
    if (!$wizard.WaitForExit(10000) -or $wizard.ExitCode -ne 0) { throw 'Setup failed to exit normally' }
}

Assert-AortaAbsent
$verify = Start-Process -FilePath $exe -ArgumentList '--verify' -WindowStyle Hidden -Wait -PassThru
if ($verify.ExitCode -ne 0) { throw 'Embedded MSI verification failed' }
Start-AortaSetup
Invoke-AortaControl 'Continue'
Invoke-AortaControl 'Create a desktop shortcut'
Invoke-AortaControl 'Install Aorta'
Invoke-AortaControl 'Launch Aorta'
Wait-AortaSetup
foreach ($path in $registration, $startLink, $desktopLink, $editor, $icon) {
    if (!(Test-Path -LiteralPath $path)) { throw "Missing $path" }
}

function Test-AortaWindow {
    $until = [DateTime]::UtcNow.AddSeconds(15)
    do {
        Start-Sleep -Milliseconds 200
        $running = Get-Process -Name aorta -ErrorAction SilentlyContinue |
            Where-Object { $_.Path -eq $editor -and $_.MainWindowTitle -like '*Aorta' }
    } while (!$running -and [DateTime]::UtcNow -lt $until)
    if (!$running -or !$running.CloseMainWindow() -or !$running.WaitForExit(10000)) {
        throw 'The installed editor failed to open and close'
    }
}
Test-AortaWindow

# Remove only the matching, newly installed asset. Repair must put it back.
$expected = (Get-FileHash -LiteralPath (Join-Path $PSScriptRoot '..\..\assets\aorta-128.png')).Hash
if ((Get-FileHash -LiteralPath $icon).Hash -ne $expected) { throw 'Unexpected installed icon' }
Remove-Item -LiteralPath $icon
Start-AortaSetup
Invoke-AortaControl 'Repair Aorta'
Invoke-AortaControl 'Launch Aorta'
Wait-AortaSetup
if ((Get-FileHash -LiteralPath $icon).Hash -ne $expected) { throw 'Repair failed' }

Test-AortaWindow
Start-AortaSetup
Invoke-AortaControl 'Uninstall Aorta'
Invoke-AortaControl 'Uninstall'
Invoke-AortaControl 'Done'
Wait-AortaSetup
Assert-AortaAbsent
Write-Output 'Verified setup, both shortcuts, launch, repair and removal.'
