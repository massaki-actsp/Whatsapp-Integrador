$ErrorActionPreference = "Stop"
$perfil = Join-Path $env:LOCALAPPDATA ".integrador-privado"
New-Item -ItemType Directory -Force -Path $perfil | Out-Null
$usuario = [System.Security.Principal.WindowsIdentity]::GetCurrent().User
foreach ($caminho in @($perfil, "$PSScriptRoot\.env", "$PSScriptRoot\ponte\.env", "$PSScriptRoot\privado.db")) {
    if (!(Test-Path -LiteralPath $caminho)) { continue }
    $item = Get-Item -LiteralPath $caminho -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw "Link recusado" }
    $acl = Get-Acl -LiteralPath $caminho
    $acl.SetAccessRuleProtection($true,$false)
    foreach ($regra in @($acl.Access)) { $acl.RemoveAccessRuleSpecific($regra) }
    $propagar = if ($item.PSIsContainer) { "ContainerInherit,ObjectInherit" } else { "None" }
    $acesso = [System.Security.AccessControl.FileSystemAccessRule]::new($usuario, "FullControl", $propagar, "None", "Allow")
    $acl.AddAccessRule($acesso)
    Set-Acl -LiteralPath $caminho -AclObject $acl
}
Write-Output "Permissoes atualizadas para o usuario atual."
