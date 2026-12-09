[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
# Instala o auto-push nos repositórios.
#
# Depois de rodar isto, todo commit feito no repositório é enviado sozinho
# para o GitHub. O hook fica versionado em .githooks/post-commit.
#
# Uso:  pwsh tools/instalar-hooks.ps1

$erro = $null

$repos = @(
    "H:\projeto\leituras",
    "H:\projeto\leituras-fotos"
)

foreach ($repo in $repos) {
    if (-not (Test-Path (Join-Path $repo ".git"))) {
        Write-Host "pulado (não é repositório git): $repo" -ForegroundColor Yellow
        continue
    }

    $hook = Join-Path $repo ".githooks\post-commit"
    if (-not (Test-Path $hook)) {
        Write-Host "pulado (sem .githooks/post-commit): $repo" -ForegroundColor Yellow
        continue
    }

    Push-Location $repo
    git config core.hooksPath .githooks

    # garante permissão de execução do hook
    git update-index --add --chmod=+x .githooks/post-commit 2>$null | Out-Null

    $ativo = git config --get core.hooksPath
    Pop-Location

    if ($ativo -eq ".githooks") {
        Write-Host "auto-push ativado em: $repo" -ForegroundColor Green
    } else {
        Write-Host "falhou em: $repo" -ForegroundColor Red
        $erro = $true
    }
}

if (-not $erro) {
    Write-Host ""
    Write-Host "Pronto. Agora todo commit sobe sozinho para o GitHub."
    Write-Host "Para desligar em um repositório:  git config --unset core.hooksPath"
}
