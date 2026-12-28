> **Aggiornamento v0.1:** il lettore Radeon/OpenCL sperimentale è implementato, con una prima verifica dell’inventario su GPU AMD integrata. Non rileva CU/WGP fisiche, shader, unità escluse o potenziamento. Usa `--vendor amd` o il selettore NVIDIA / AMD Radeon nella finestra. I download sono eseguibili diretti, senza ZIP aggiuntivi. La tabella di supporto dettagliata e aggiornata è nel [README inglese](README.md#compatibility-and-validation).

[🇬🇧 English](README.md) · **🇮🇹 Italiano** · [🇹🇼 繁體中文](README.zh-Hant.md)

# **GPU Inspector — TPC Future Unlock**

![GPU Inspector — TPC Future Unlock](assets/project-banner.svg)

[![MIT](assets/badge-license.svg)](LICENSE) ![v0.1](assets/badge-version.svg) ![CLI and Desktop](assets/badge-editions.svg) ![Offline](assets/badge-offline.svg)

**Conoscere la GPU prima di attribuirle un potenziale non dimostrato.**

Progetto di studio open source e indipendente di **[lollociko](https://github.com/lollociko)**. La prima release **v0.1** offre diagnosi locale con due programmi distinti: console PowerShell e applicazione desktop.

> **Funzioni attuali:** lettura delle unità attive, confronto con configurazioni documentate, breve test matematico ed esportazione di report verificabili. **La riattivazione non è implementata.** Il sottotitolo descrive un obiettivo futuro, non una funzione di sblocco disponibile.

## **Anteprima della console**

![Output console con core attivi, non abilitati e incremento condizionale del numero di core](assets/console-preview.png)

*Illustrazione stilizzata ricavata da output reale su RTX 5070; non è uno screenshot del sistema operativo. Il +4,17% riguarda il numero di core sotto un'ipotesi non verificata, non FPS o velocità misurata.*

## **Cosa offre oggi**

- **Due download separati:** Console/CLI e Desktop/GUI.
- **Acquisizione locale:** modello, SM e core attivi letti dal driver NVIDIA installato.
- **Confronto documentato:** totali del chip solo con un profilo preciso; i dati sconosciuti non diventano zero.
- **Grafici leggibili:** unità abilitate verdi e non abilitate rosse, senza inventare posizioni fisiche.
- **Potenziale condizionale:** totale raggiungibile soltanto nell'ipotesi che tutte le unità escluse fossero funzionanti e riattivabili.
- **Report offline:** HTML, JSON e stampa/PDF, senza telemetria o invii automatici.

## **Scegli la tua versione**

| Console / PowerShell | Desktop / grafica |
|---|---|
| `gpu-inspector.exe` | `GPU-Inspector-Desktop.exe` |
| `gpu-inspector.exe` | `GPU-Inspector-Desktop.exe` |
| Comandi, automazione, JSON e installazione facoltativa per l'utente | Mouse, conteggi visibili e generazione dei report |

I file sono pronti per la revisione locale. I collegamenti pubblici saranno aggiunti dopo la pubblicazione. Entrambi includono Python; la versione shell non apre la GUI. Cyber Neon è lo stile della copia di prova.

## **Scopo di studio e sviluppi futuri**

L'obiettivo è raccogliere evidenze affidabili sulla configurazione e sulle capacità documentate delle GPU. Il conteggio delle unità escluse non ne dimostra il funzionamento o la recuperabilità. Un'eventuale funzione futura di configurazione hardware richiederebbe documentazione e verifica separate prima di essere presentata come disponibile.

**La verifica di altre Radeon e di altri profili hardware prosegue con la community.** Desktop, console e report HTML supportano inglese (predefinito), italiano e cinese tradizionale. Il selettore in alto a destra della finestra aggiorna l’interfaccia e determina la lingua del report. Nella console usa `-language` per il menu oppure `--lang en|it|zh-Hant`. Vedi la [roadmap](ROADMAP.md).

## **Vuoi collaborare?**

Sono benvenuti profili hardware verificati, segnalazioni riproducibili, documentazione, traduzioni, miglioramenti grafici e pacchettizzazione. Leggi la [guida ai contributi](CONTRIBUTING.md), i [modelli per le segnalazioni](.github/ISSUE_TEMPLATE) e il [modello per le pull request](.github/pull_request_template.md). Condividi dati minimi e anonimizzati, senza dump completi del PC.

**Licenza:** [MIT](LICENSE). I componenti di terzi mantengono le proprie licenze: [note](THIRD_PARTY_NOTICES.md). [Privacy](PRIVACY.md) · [Regole della community](CODE_OF_CONDUCT.md) · [Segnalazioni di sicurezza](SECURITY.md)

---

## Console portatile

Scarica l’eseguibile console e apri PowerShell nella cartella:

```powershell
.\gpu-inspector.exe --summary --lang it
.\gpu-inspector.exe --list
.\gpu-inspector.exe --json
.\gpu-inspector.exe --test --report .\report.html --lang it --no-open
```

Il riepilogo mostra modello rilevato, chip se documentato, SM e core accesi, core non abilitati se determinabili, ed eventuale aumento ipotetico del numero di core. I dati sconosciuti non diventano zero.

## Installazione console facoltativa

```powershell
.\gpu-inspector.exe --install --dry-run
.\gpu-inspector.exe --install
```

`--dry-run` mostra solo il piano. L'installazione effettiva copia il programma sotto LocalAppData dell'utente, verifica la copia e aggiunge il comando al PATH dell'utente. È offline, non richiede amministratore e non aggiunge servizi o avvii automatici.

Apri una **nuova finestra PowerShell** dopo l'installazione:

```powershell
gpu-inspector --summary --lang it
gpu-inspector --test --report .\report.html --lang it --no-open
```

Puoi anche continuare a usare l'eseguibile portatile senza installarlo. Il progetto non è ancora pubblicato: non è previsto un comando che scarichi da un URL pubblico inesistente.

## Versione desktop

Apri `Avvia-in-italiano.cmd` o l'eseguibile grafico. Seleziona la GPU, scegli se includere il test di calcolo e premi **Genera report grafico**. Puoi salvare l'HTML, esportare i dati JSON e stampare/salvare in PDF dal browser.

## Letture e limiti

- CUDA/NVML locali leggono SM e core attivi. Non sono servizi internet.
- Profili del chip completo: RTX 5090 2B85, 5080 2C02, 5070 Ti 2C05 e 5070 2F04. Nome e ID PCI devono corrispondere.
- 5060 Ti 2D04, 5060 2D05 e 5050 2D83 hanno un riferimento per le specifiche del modello; il totale fisico completo rimane sconosciuto in questa versione.
- Laptop, ID diversi e varianti restano leggibili se il driver lo consente; non ricevono automaticamente i totali della versione desktop.
- Verifica su hardware: RTX 5070, Windows x64. Gli altri profili hanno test con dati simulati, non una verifica su ciascuna GPU reale.
- Radeon: lettore OpenCL sperimentale. Il conteggio riporta le unità esposte dal driver, mentre CU/WGP fisiche, shader e unità escluse restano sconosciuti.

Verde = abilitato. Rosso = differenza rispetto al chip completo documentato, non prova di guasto o recuperabilità. Lo schema non è una mappa fisica: la posizione OFF resta sconosciuta. Il test mostra ID SM di esecuzione; non localizza i blocchi spenti.

Per una 5070 con 6.144 core rispetto ai 6.400 del GB205 completo: 256 core di differenza, **+4,17% di core** se fossero tutti funzionanti e riattivabili. Non è una previsione di FPS o velocità. Non è implementato alcun comando di riattivazione; il titolo richiama un obiettivo futuro.

Il test facoltativo controlla 1.048.576 risultati aritmetici FP32 e riporta errori, tempi e SM osservati. Non certifica ogni singolo core e non testa unità disabilitate. Il programma non legge dischi/partizioni, non carica driver di probe e non modifica firmware, fuse, maschere di abilitazione, tensioni o frequenze.

[Comandi completi](docs/COMANDI.md) · [Privacy](PRIVACY.md) · [Documentazione tecnica e fonti](README.md)

## Ricreare le due versioni dal sorgente

```powershell
python -m pip install -r requirements-build.txt
.\build-windows.ps1 -Edition CLI
.\build-windows.ps1 -Edition Desktop
```

Oppure `-Edition Both`. Il risultato è nelle cartelle `dist/CLI` e `dist/Desktop`. Per avviare direttamente il sorgente: `python gpu_cli.py --summary --lang it` oppure `python gpu_desktop.py --lang it`.

Codici di uscita CLI: 0 riuscito, 1 errore, 2 risultato matematico non corrispondente. `--demo` usa dati simulati chiaramente etichettati. I file esistenti vengono conservati salvo `--force`.
