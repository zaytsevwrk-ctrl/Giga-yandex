# PowerShell script to remove apidev.azure-api-center extension

Write-Host "Removing apidev.azure-api-center extension..." -ForegroundColor Yellow

# VS Code extensions path
$extensionsPath = "$env:USERPROFILE\.vscode\extensions"

# Find extension folder
$extensionFolder = Get-ChildItem -Path $extensionsPath -Directory | Where-Object { $_.Name -like "*azure-api-center*" }

if ($extensionFolder) {
    Write-Host "Found extension: $($extensionFolder.FullName)" -ForegroundColor Green
    
    try {
        # Remove extension folder
        Remove-Item -Path $extensionFolder.FullName -Recurse -Force
        Write-Host "Extension successfully removed!" -ForegroundColor Green
    }
    catch {
        Write-Host "Error removing extension: $($_.Exception.Message)" -ForegroundColor Red
    }
}
else {
    Write-Host "Extension apidev.azure-api-center not found" -ForegroundColor Yellow
}

# Also check Cursor extensions
$cursorExtensionsPath = "$env:USERPROFILE\.cursor\extensions"
if (Test-Path $cursorExtensionsPath) {
    Write-Host "Checking Cursor extensions..." -ForegroundColor Yellow
    
    $cursorExtensionFolder = Get-ChildItem -Path $cursorExtensionsPath -Directory | Where-Object { $_.Name -like "*azure-api-center*" }
    
    if ($cursorExtensionFolder) {
        Write-Host "Found extension in Cursor: $($cursorExtensionFolder.FullName)" -ForegroundColor Green
        
        try {
            Remove-Item -Path $cursorExtensionFolder.FullName -Recurse -Force
            Write-Host "Cursor extension successfully removed!" -ForegroundColor Green
        }
        catch {
            Write-Host "Error removing Cursor extension: $($_.Exception.Message)" -ForegroundColor Red
        }
    }
}

Write-Host "Done! Restart VS Code/Cursor to apply changes." -ForegroundColor Green
