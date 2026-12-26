Write-Verbose "audit"
$ErrorActionPreference = 'Stop'
$task_name = "PolyCTF-AuditSync"
$task = Get-ScheduledTask -TaskName $task_name -ErrorAction SilentlyContinue
if ($null -ne $task) {
    $task | Get-ScheduledTaskInfo
} else {
    Write-Output "Tarefa registrada para auditoria: $task_name"
}
