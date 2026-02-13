#!/usr/bin/env powershell
# Quick deployment script for GitHub
# Replace YOUR_USERNAME with your actual GitHub username

Write-Host "🚀 Deploying to GitHub..." -ForegroundColor Cyan
Write-Host ""

# Prompt for GitHub username
$username = Read-Host "Enter your GitHub username"
$repoName = "paddleocr-invoice-processor"

Write-Host ""
Write-Host "Repository will be: https://github.com/$username/$repoName" -ForegroundColor Yellow
$confirm = Read-Host "Is this correct? (y/n)"

if ($confirm -ne "y") {
    Write-Host "Aborted." -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "Step 1: Renaming branch to 'main'..." -ForegroundColor Green
git branch -M main

Write-Host "Step 2: Adding remote..." -ForegroundColor Green
git remote add origin "https://github.com/$username/$repoName.git"

Write-Host "Step 3: Pushing to GitHub..." -ForegroundColor Green
git push -u origin main

Write-Host ""
Write-Host "✅ Code pushed to GitHub!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Go to https://share.streamlit.io/" -ForegroundColor White
Write-Host "2. Sign in with GitHub" -ForegroundColor White
Write-Host "3. Click 'New app'" -ForegroundColor White
Write-Host "4. Select repository: $username/$repoName" -ForegroundColor White
Write-Host "5. Main file path: streamlit_app.py" -ForegroundColor White
Write-Host "6. Click 'Deploy!'" -ForegroundColor White
Write-Host ""
Write-Host "Your app will be live at: https://$repoName-xxx.streamlit.app" -ForegroundColor Yellow
