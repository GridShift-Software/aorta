# Cost the actual MSI with Windows Installer. Never enter InstallInitialize.
param([Parameter(Mandatory)][string]$Msi)

$ErrorActionPreference = "Stop"
$package = (Resolve-Path -LiteralPath $Msi).Path
$installer = New-Object -ComObject WindowsInstaller.Installer
$installer.UILevel = 2
$profilePath = Join-Path ([IO.Path]::GetTempPath()) ("aorta-msi-" + [guid]::NewGuid())
$target = Join-Path $profilePath "Programs\Aorta"
$bin = Join-Path $target "bin"
$editor = Join-Path $bin "aorta.exe"

function Test-AortaSelection([bool]$Desktop, [bool]$Conflict) {
    # Ignore the machine's installed-product state and simulate a fresh profile.
    $session = $installer.OpenPackage($package, 1)
    try {
        $type = $session.GetType()
        $type.InvokeMember("Property", "SetProperty", $null, $session, @("LocalAppDataFolder", "$profilePath\"))
        if ($Desktop) {
            $type.InvokeMember("Property", "SetProperty", $null, $session, @("DESKTOPSHORTCUT", "1"))
        }
        foreach ($action in "FindRelatedProducts", "AppSearch", "LaunchConditions", "CostInitialize", "FileCost", "CostFinalize") {
            $result = $session.DoAction($action)
            if ($action -eq "LaunchConditions" -and $Conflict) {
                if ($result -ne 3) { throw "Setup accepted a conflicting executable" }
                return
            }
            if ($result -ne 1) { throw "$action failed with status $result" }
        }
        $root = $type.InvokeMember("Property", "GetProperty", $null, $session, @("AortaRoot"))
        if ($root -ne "$target\") { throw "Unexpected target $root" }
        foreach ($feature in "Editor", "Desktop") {
            $state = $type.InvokeMember("FeatureRequestState", "GetProperty", $null, $session, @($feature))
            if (($state -eq 3) -ne ($feature -eq "Editor" -or $Desktop)) {
                throw "Unexpected feature state $feature=$state with Desktop=$Desktop"
            }
        }
    } finally {
        [void][Runtime.InteropServices.Marshal]::FinalReleaseComObject($session)
    }
}

Test-AortaSelection $false $false
Test-AortaSelection $true $false
try {
    [void][IO.Directory]::CreateDirectory($bin)
    Set-Content -LiteralPath $editor -Value "Unmanaged editor" -NoNewline
    Test-AortaSelection $false $true
} finally {
    [IO.File]::Delete($editor)
    foreach ($folder in $bin, $target, (Join-Path $profilePath "Programs"), $profilePath) {
        if ([IO.Directory]::Exists($folder)) { [IO.Directory]::Delete($folder) }
    }
}
Write-Output "Verified per-user target, desktop shortcut selection and conflict detection."
