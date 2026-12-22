# Diagnóstico somente leitura. Não encerra processos e não imprime linhas de comando.
$ErrorActionPreference = 'Stop'
$perfil = Join-Path $env:LOCALAPPDATA '.integrador-privado\session'
try {
    $processos = @(Get-CimInstance Win32_Process)
    $ocupantes = @($processos | Where-Object {
        $_.Name -in 'chrome.exe','msedge.exe','chromium.exe' -and $_.CommandLine -and
        $_.CommandLine.IndexOf($perfil,[StringComparison]::OrdinalIgnoreCase) -ge 0
    })
    if (!$ocupantes.Count) {
        Write-Output 'Nenhum processo de navegador correspondente encontrado. Isto nao garante que o perfil esteja livre.'
    } else {
        Write-Output ('Processos que referenciam o perfil: ' + $ocupantes.Count)
        $ocupantes | Select-Object Name,ProcessId,ParentProcessId | Format-Table -AutoSize
        Write-Output 'Pare a ponte pelo Ctrl+C do terminal original. Nao encerre o Chrome pessoal e nao apague a sessao.'
    }
} catch {
    Write-Warning 'Nao foi possivel consultar os processos. Feche a ponte normalmente; reinicie o Windows se o conflito persistir.'
    exit 2
}
