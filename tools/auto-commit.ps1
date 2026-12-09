[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
# Vigia a pasta e faz commit + push sozinho quando algum arquivo muda.
#
# Uso:
#   pwsh tools/auto-commit.ps1                      # vigia o repositório desta pasta
#   pwsh tools/auto-commit.ps1 -Repo "H:\outra"     # vigia outro repositório
#   pwsh tools/auto-commit.ps1 -Intervalo 60        # checa a cada 60 segundos
#   pwsh tools/auto-commit.ps1 -UmaVez              # só uma varredura e sai
#
# Para rodar junto com o Windows: veja o README (seção Auto-push).

param(
    [string]$Repo = "",
    [int]$Intervalo = 30,
    [switch]$UmaVez
)

if ([string]::IsNullOrWhiteSpace($Repo)) {
    $Repo = Split-Path -Parent $PSScriptRoot
}

$Repo = (Resolve-Path $Repo).Path

if (-not (Test-Path (Join-Path $Repo ".git"))) {
    Write-Host "Não é um repositório git: $Repo" -ForegroundColor Red
    exit 1
}

Write-Host "Vigiando: $Repo" -ForegroundColor Cyan
Write-Host "Intervalo: ${Intervalo}s  ·  Ctrl+C para parar`n"

while ($true) {
    $mudancas = git -C $Repo status --porcelain 2>$null

    if ($LASTEXITCODE -ne 0) {
        Write-Host "Repositório inacessível. Tentando de novo em ${Intervalo}s..." -ForegroundColor Yellow
        Start-Sleep -Seconds $Intervalo
        continue
    }

    if (-not [string]::IsNullOrWhiteSpace($mudancas)) {
        # espera o próximo ciclo para agrupar gravações em lote
        Start-Sleep -Seconds $Intervalo
        $mudancas = git -C $Repo status --porcelain 2>$null
        if ([string]::IsNullOrWhiteSpace($mudancas)) { continue }

        $quantos = ($mudancas -split "`n").Count
        $quando = Get-Date -Format "dd/MM/yyyy HH:mm"

        git -C $Repo add -A 2>$null | Out-Null
        git -C $Repo commit -m "auto: $quantos arquivo(s) alterados em $quando" 2>$null | Out-Null

        if ($LASTEXITCODE -eq 0) {
            if ((git -C $Repo push 2>$null) -ne $null) {
                Write-Host "[$quando] commit feito e enviado ($quantos arquivo(s))" -ForegroundColor Green
            } else {
                Write-Host "[$quando] commit feito ($quantos arquivo(s))" -ForegroundColor Green
            }
        } else {
            Write-Host "[$quando] nada para commitar" -ForegroundColor DarkGray
        }
    }

    if ($UmaVez) { break }
    Start-Sleep -Seconds $Intervalo
}
