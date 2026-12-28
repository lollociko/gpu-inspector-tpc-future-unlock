> **v0.1 更新：**已實作實驗性 Radeon/OpenCL 讀取器，並完成一款 AMD 內建 GPU 的初步列舉驗證。實體 CU/WGP、著色器、未啟用單元與增幅仍未知。使用 `--vendor amd` 或桌面 NVIDIA / AMD Radeon 選單。下載為直接執行檔，無額外 ZIP。[英文相容性表](README.md#compatibility-and-validation)為完整最新說明。

[🇬🇧 English](README.md) · [🇮🇹 Italiano](README.it.md) · **🇹🇼 繁體中文**

# **GPU Inspector — TPC Future Unlock**

![GPU Inspector — TPC Future Unlock](assets/project-banner.svg)

[![MIT](assets/badge-license.svg)](LICENSE) ![v0.1](assets/badge-version.svg) ![CLI and Desktop](assets/badge-editions.svg) ![Offline](assets/badge-offline.svg)

**先了解 GPU 的實際狀態，再評估尚未證實的潛力。**

這是由 **[lollociko](https://github.com/lollociko)** 建立的獨立開源研究專案。首個版本 **v0.1** 提供兩個獨立程式：命令列版與桌面圖形版，均在本機執行 GPU 診斷。

> **目前功能：**讀取已啟用的運算單元、比較有文件依據的配置、執行簡短算術檢查，以及匯出可追溯的報告。**尚未實作重新啟用功能。**「TPC Future Unlock」是未來目標，不代表現在已有解鎖能力。

## **命令列預覽**

![顯示已啟用核心、未啟用核心與條件式核心數量增幅的命令列輸出](assets/console-preview.png)

*此圖是根據 RTX 5070 的實際命令列輸出製作的風格化插圖，並非作業系統螢幕截圖。+4.17% 指的是在未驗證條件下的核心數量增幅，不是 FPS 或實測效能提升。*

## **選擇版本**

| 命令列 / PowerShell | 桌面圖形介面 |
|---|---|
| `gpu-inspector.exe` | `GPU-Inspector-Desktop.exe` |
| `gpu-inspector.exe` | `GPU-Inspector-Desktop.exe` |
| 指令、自動化、JSON、可選的使用者安裝 | 滑鼠操作、核心數量顯示、報告產生 |

兩個 Windows x64 執行檔均已包含 Python。命令列版不會載入 Tkinter 或開啟圖形介面。公開下載連結將在審查與發佈後加入；目前不宣稱已有上線的下載網址。

## **目前可用的功能**

- 透過本機 NVIDIA 驅動程式讀取顯示卡型號、已啟用 SM 與 CUDA 核心數量。
- 只有精確符合已記錄配置的裝置，才會比較完整晶片的文件化總數。
- 已啟用單元以綠色顯示；未啟用單元以紅色顯示。未知值保持未知，不會改成零。
- 匯出獨立 HTML、JSON，並透過瀏覽器列印或存成 PDF。
- 無遙測、無自動上傳；診斷不需要網際網路。

## **命令列使用方式**

解壓縮命令列版本，在該資料夾開啟 PowerShell：

```powershell
.\gpu-inspector.exe --summary --lang en
.\gpu-inspector.exe --list
.\gpu-inspector.exe --json
.\gpu-inspector.exe --test --report .\report.html --lang en --no-open
.\gpu-inspector.exe --summary --color always
.\gpu-inspector.exe --summary --plain
```

英文是預設語言。桌面、命令列和 HTML 報告均支援英文、義大利文與繁體中文。先在桌面視窗右上方選擇語言，再產生報告；報告會使用相同語言。命令列使用 `-language` 選單或 `--lang zh-Hant`。部分驅動程式診斷與 JSON 欄位名稱仍為英文。`--color auto|always|never` 控制終端機色彩；JSON 不會加入色彩控制碼。

## **可選的本機安裝**

```powershell
.\gpu-inspector.exe --install --dry-run
.\gpu-inspector.exe --install
```

第一個指令只顯示計畫，不修改檔案、登錄或 PATH。第二個指令將命令列程式安裝到目前使用者的 LocalAppData，驗證複本並加入使用者 PATH，不需要管理員權限或網路。安裝後開啟新的 PowerShell 視窗：

```powershell
gpu-inspector --summary --lang en
```

也可以不安裝，直接使用可攜式執行檔。安裝不會在掃描時自動發生。

## **桌面版**

開啟 `GPU-Inspector-Desktop.exe`，選擇 GPU，可選擇加入算術檢查，再產生 HTML 報告。圖形版使用 Cyber Neon 視覺樣式。它不需要終端機，也不會刷寫 GPU 韌體。

## **相容性與證據**

硬體實測目前為 **Windows x64 的 RTX 5070**。其他配置已通過測試資料驗證，但尚未逐一實測真實顯示卡。需要正常的 NVIDIA 驅動程式；不需要 CUDA Toolkit。Linux 原始碼模式尚未通過實機驗證。

| 精確裝置配置 | 文件化完整晶片 |
|---|---|
| RTX 5090 / PCI 10DE:2B85 | GB202：192 SM / 24,576 CUDA 核心 |
| RTX 5080 / PCI 10DE:2C02 | GB203：84 SM / 10,752 CUDA 核心 |
| RTX 5070 Ti / PCI 10DE:2C05 | GB203：84 SM / 10,752 CUDA 核心 |
| RTX 5070 / PCI 10DE:2F04 | GB205：50 SM / 6,400 CUDA 核心 |

RTX 5060 Ti 2D04、5060 2D05、5050 2D83 可讀取作用中的數量，並分別提供產品規格參考 4,608、3,840、2,560 核心；本版本不把這些產品規格當成完整晶片總數。筆電、其他 PCI ID 或不同晶片變體不會直接套用桌面版總數。

**Radeon 採用實驗性 OpenCL 讀取器。** 顯示驅動程式回報的執行單元數量，實體 CU/WGP 和未啟用單元數量仍為未知。

## **限制與條件式潛力**

以 6,144 個作用中核心與 GB205 文件中的 6,400 個核心比較，差額為 256 個：若全部可正常工作且可重新啟用，核心數量才會增加 **4.17%**。這不代表相同幅度的效能提升。

紅色不代表已證實故障或可恢復。圖示是數量示意，不是 GPC/TPC 實體位置圖。停用單元的實體位置、健康狀態與可重新啟用性仍未知。測試中的 SM ID 是執行識別碼，不能用來推定 OFF 的座標。

可選算術檢查使用約 4.1 MiB 暫存顯示記憶體，驗證 1,048,576 個 FP32 結果，並記錄暖機後七次執行時間。它不是原廠測試、峰值效能測試或每個核心的健康保證，也無法測試停用單元。

程式不列舉磁碟與分割區，不載入探測用核心驅動程式，也不修改韌體、啟用遮罩、電壓或時脈。報告不包含 GPU 序號/UUID、使用者名稱、主機名稱、PCI 匯流排位址或本機檔案路徑。詳見 [PRIVACY.md](PRIVACY.md)。

## **研究方向與合作**

本專案著重於可驗證的 GPU 配置資訊。未來功能仍需獨立的文件依據與硬體驗證；不承諾特定顯示卡可以解鎖，也不承諾時間表。[ROADMAP.md](ROADMAP.md) 列出 Radeon、更多實測配置、介面翻譯與報告改善等工作。

歡迎硬體測試、重現步驟、文件、翻譯、UI 與封裝方面的貢獻。請閱讀 [CONTRIBUTING.md](CONTRIBUTING.md)、[問題範本](.github/ISSUE_TEMPLATE) 與 [PR 範本](.github/pull_request_template.md)。不要公開含有個人識別資訊的完整硬體轉儲。

## **由原始碼執行與建置**

需要 64 位元 Python 3.10+；桌面版另外需要 Tkinter。執行時不需要額外 Python 套件。

```powershell
python gpu_cli.py --summary --lang en
python gpu_desktop.py --lang en
python -m unittest discover -s tests -v
node --test tests/report_ui.test.cjs
python -m pip install -r requirements-build.txt
.\build-windows.ps1 -Edition Both
```

也可使用 `-Edition CLI` 或 `-Edition Desktop`。兩個輸出分別位於 `dist/CLI` 與 `dist/Desktop`。GitHub workflow 產生分開的構件，但不會測試實體 GPU。CLI 結束碼：0 成功、1 設定/讀取/測試錯誤、2 算術結果不符。`--demo` 只使用明確標示的模擬資料。除非指定 `--force`，否則不覆寫已有 HTML 報告。

## **授權與來源**

原始碼採 [MIT 授權](LICENSE)。第三方元件保留各自授權，請見 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。本專案與 NVIDIA、AMD、Microsoft 無隸屬或背書關係。技術來源請見英文 [README](README.md#sources)；[社群規則](CODE_OF_CONDUCT.md) · [安全回報](SECURITY.md)。
