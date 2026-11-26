rule SOC_Suspicious_File_Marker
{
    meta:
        author = "Advanced SOC"
        severity = "high"
        description = "Synthetic suspicious file detection"

    strings:
        $marker = "SOC_MALWARE_TEST"

    condition:
        $marker
}

rule SOC_Threat_Intelligence_Domain
{
    meta:
        author = "Advanced SOC"
        severity = "high"

    strings:
        $domain = "suspicious-login.example" nocase

    condition:
        $domain
}

rule SOC_Sensitive_Data_Marker
{
    meta:
        author = "Advanced SOC"
        severity = "medium"

    strings:
        $marker = "SOC_CONFIDENTIAL_TEST"

    condition:
        $marker
}
