rule SilentTrace_Persistence_Check {
    meta:
        description = "Detecta unidade de persistencia fora do inventario padrao"
        scope = "defensive-dfir"
    strings:
        $unit = "sync-metrics.timer"
    condition:
        $unit
}
