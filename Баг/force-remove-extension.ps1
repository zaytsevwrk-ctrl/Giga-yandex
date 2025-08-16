# Force remove apidev.azure-api-center extension from all locations

Write-Host "Force removing apidev.azure-api-center extension..." -ForegroundColor Red

# List of possible extension locations
$extensionPaths = @(
    "$env:USERPROFILE\.vscode\extensions",
    "$env:USERPROFILE\.cursor\extensions",
    "$env:APPDATA\Code\User\extensions",
    "$env:APPDATA\Cursor\User\extensions",
    "$env:LOCALAPPDATA\Programs\Microsoft VS Code\resources\app\extensions",
    "$env:LOCALAPPDATA\Programs\Cursor\resources\app\extensions"
)

$foundAndRemoved = $false

foreach ($path in $extensionPaths) {
    if (Test-Path $path) {
        Write-Host "Checking: $path" -ForegroundColor Yellow
        
        # Find extension folders
        $extensionFolders = Get-ChildItem -Path $path -Directory | Where-Object { 
            $_.Name -like "*azure-api-center*" -or 
            $_.Name -like "*apidev*" 
        }
        
        foreach ($folder in $extensionFolders) {
            Write-Host "Found: $($folder.FullName)" -ForegroundColor Green
            
            try {
                # Rename folder first (safer than immediate deletion)
                $newName = "$($folder.Name).DISABLED"
                Rename-Item -Path $folder.FullName -NewName $newName -Force
                Write-Host "Renamed to: $newName" -ForegroundColor Green
                $foundAndRemoved = $true
                
                # Then remove after a delay
                Start-Sleep -Seconds 1
                Remove-Item -Path "$path\$newName" -Recurse -Force
                Write-Host "Completely removed!" -ForegroundColor Green
            }
            catch {
                Write-Host "Error: $($_.Exception.Message)" -ForegroundColor Red
            }
        }
    }
}

if (-not $foundAndRemoved) {
    Write-Host "Extension not found in standard locations" -ForegroundColor Yellow
    Write-Host "Trying to disable via VS Code settings..." -ForegroundColor Yellow
    
    # Create a more aggressive settings file
    $settingsContent = @"
{
    "extensions.enableProposedApi": false,
    "extensions.ignoreProposedApi": true,
    "extensions.disabledExtensionIds": ["apidev.azure-api-center"],
    "extensions.ignoreRecommendations": true,
    "workbench.enableExperiments": false
}
"@
    
    $settingsPath = "$env:USERPROFILE\.vscode\settings.json"
    if (Test-Path $settingsPath) {
        $currentSettings = Get-Content $settingsPath | ConvertFrom-Json
        $currentSettings | Add-Member -Name "extensions.disabledExtensionIds" -Value @("apidev.azure-api-center") -MemberType NoteProperty -Force
        $currentSettings | ConvertTo-Json -Depth 10 | Set-Content $settingsPath
        Write-Host "Updated VS Code settings" -ForegroundColor Green
    }
}

Write-Host "Done! Restart VS Code/Cursor immediately." -ForegroundColor Green
Write-Host "If extension still loads, you may need to uninstall it manually from VS Code." -ForegroundColor Yellow
