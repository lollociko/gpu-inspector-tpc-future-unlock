"""Local desktop strings. No system identifiers or persisted preferences."""

LANGUAGES = (("en", "🇬🇧 English"), ("it", "🇮🇹 Italiano"), ("zh-Hant", "🇹🇼 繁體中文"))

TEXT = {
    "en": {
        "language": "Language / Lingua / 語言", "author": "Author: ",
        "offline": "Offline · Local reads · No uploads", "reading": "Reading GPU configuration…",
        "ready": "Configuration read from the local driver", "read_error": "Could not read the GPU",
        "active": "ENABLED CORES", "off": "NOT ENABLED", "total": "COMPLETE DIE", "potential": "CORE POTENTIAL",
        "enabled": "ENABLED", "chart_note": "1 block = 1 SM | count diagram, physical OFF positions unknown",
        "note": "Green = active. Red = not enabled, not necessarily defective.\nPhysical OFF positions, defects and re-enableability: unknown.\nThe report shows counts and does not change GPU configuration.",
        "hypothesis": "If all excluded cores worked and could be enabled, the total could reach {total} CUDA cores (+{percentage}% cores). Performance gain is unknown.",
        "unknown_potential": "Complete die total and hypothetical increase: unknown for this profile.",
        "test": "Include a short compute check (uses the GPU)", "save": "Generate graphical report",
        "save_title": "Save report", "generating": "Generating report…", "testing": "Running compute check and generating report…",
        "saved": "Report saved: ",
    },
    "it": {
        "language": "Lingua / Language / 語言", "author": "Autore: ",
        "offline": "Offline · Lettura locale · Nessun upload", "reading": "Lettura della GPU in corso…",
        "ready": "Configurazione letta dal driver locale", "read_error": "Lettura della GPU non riuscita",
        "active": "CORE ACCESI", "off": "NON ABILITATI", "total": "CHIP COMPLETO", "potential": "POTENZIALE CORE",
        "enabled": "ABILITATI", "chart_note": "1 blocco = 1 SM | schema quantitativo, posizioni fisiche OFF sconosciute",
        "note": "Verde = attivi. Rosso = non abilitati, non necessariamente guasti.\nPosizione fisica OFF, difetti e riattivabilità: non determinati.\nIl report mostra quantità e non modifica la scheda.",
        "hypothesis": "Se tutti i core esclusi fossero funzionanti e riattivabili, si potrebbe arrivare a {total} core CUDA (+{percentage}% di core). Il guadagno prestazionale è sconosciuto.",
        "unknown_potential": "Totale del chip e aumento ipotetico: sconosciuti per questo profilo.",
        "test": "Includi un breve test di calcolo (usa la GPU)", "save": "Genera report grafico",
        "save_title": "Salva report", "generating": "Generazione report…", "testing": "Test di calcolo e generazione report…",
        "saved": "Report salvato: ",
    },
    "zh-Hant": {
        "language": "語言 / Language / Lingua", "author": "作者：",
        "offline": "離線 · 本機讀取 · 不上傳", "reading": "正在讀取 GPU 配置…",
        "ready": "已從本機驅動程式讀取配置", "read_error": "無法讀取 GPU",
        "active": "已啟用核心", "off": "未啟用核心", "total": "完整晶片", "potential": "條件式核心增幅",
        "enabled": "已啟用", "chart_note": "每個方塊 = 1 個 SM | 數量示意，OFF 實體位置未知",
        "note": "綠色代表已啟用；紅色代表未啟用，不一定故障。\nOFF 實體位置、健康狀態與可重新啟用性皆未知。\n報告顯示數量，不會更改 GPU 配置。",
        "hypothesis": "若所有未啟用核心均正常且可重新啟用，總數可達 {total} 個 CUDA 核心（核心數量 +{percentage}%）。效能增幅未知。",
        "unknown_potential": "此配置的完整晶片總數與條件式增幅未知。",
        "test": "包含簡短運算檢查（會使用 GPU）", "save": "產生圖形報告",
        "save_title": "儲存報告", "generating": "正在產生報告…", "testing": "正在執行運算檢查並產生報告…",
        "saved": "已儲存報告：",
    },
}

TEXT["en"].update(amd_active="OPENCL COMPUTE UNITS",amd_off="NOT ENABLED: UNKNOWN",amd_total="FULL DIE: UNKNOWN",
    amd_chart="1 block = 1 reported OpenCL unit | physical CU/WGP mapping unknown",reported="REPORTED",
    amd_limit="OpenCL reports execution units, not a physical CU/WGP or shader-core map.\nDisabled units, physical positions and re-enableability are unknown.\nNo CUDA-core equivalent or potential increase is inferred.",
    amd_experimental="Experimental AMD reader · limited hardware validation",amd_test="Compute check: NVIDIA RTX 50 only",
    no_devices="No GPU is available for this vendor. Check its installed driver (AMD requires OpenCL).")
TEXT["it"].update(amd_active="UNITÀ DI CALCOLO OPENCL",amd_off="NON ABILITATI: IGNOTI",amd_total="CHIP TOTALE: IGNOTO",
    amd_chart="1 blocco = 1 unità OpenCL riportata | corrispondenza fisica CU/WGP sconosciuta",reported="RIPORTATE",
    amd_limit="OpenCL riporta unità di esecuzione, non una mappa fisica di CU/WGP o shader.\nUnità escluse, posizione fisica e riattivabilità sono sconosciute.\nNon vengono dedotti core CUDA equivalenti o potenziamenti.",
    amd_experimental="Lettore AMD sperimentale · verifica hardware limitata",amd_test="Test di calcolo: solo NVIDIA RTX 50",
    no_devices="Nessuna GPU disponibile per questo produttore. Controlla il driver (AMD richiede OpenCL).")
TEXT["zh-Hant"].update(amd_active="OPENCL 運算單元",amd_off="未啟用數量未知",amd_total="完整晶片未知",
    amd_chart="每個方塊 = 1 個 OpenCL 回報單元 | 實體 CU/WGP 對應未知",reported="驅動程式回報",
    amd_limit="OpenCL 回報執行單元，不是實體 CU/WGP 或著色器核心位置圖。\n未啟用單元、實體位置與可重新啟用性皆未知。\n不推定等效 CUDA 核心或增幅。",
    amd_experimental="實驗性 AMD 讀取器 · 硬體驗證有限",amd_test="運算檢查：僅支援 NVIDIA RTX 50",
    no_devices="此廠牌沒有可用的 GPU。請確認驅動程式（AMD 需要 OpenCL）。")


def text(language, key):
    return TEXT.get(language, TEXT["en"])[key]
