# Comandi PowerShell — GPU Inspector

Autore: lollociko. Questi sono comandi della versione console reale, non un'anteprima grafica di PowerShell.

## Prima dell'installazione: eseguibile portatile

Apri PowerShell nella cartella in cui hai scaricato l'eseguibile della console.

```powershell
# Riepilogo: modello, SM, core accesi/non abilitati e incremento ipotetico
.\gpu-inspector.exe --summary --lang it

# Elenco delle GPU esposte dai driver locali
.\gpu-inspector.exe --list

# Riepilogo AMD Radeon tramite OpenCL
.\gpu-inspector.exe --vendor amd --summary --lang it

# Salva il report Radeon e aprilo nel browser
.\gpu-inspector.exe --vendor amd --report .\radeon-report.html --lang it

# Dati JSON senza decorazioni
.\gpu-inspector.exe --json

# GPU con indice 1, se presente
.\gpu-inspector.exe --gpu 1 --summary --lang it

# Report HTML, senza test e senza aprire il browser
.\gpu-inspector.exe --report .\report.html --lang it --no-open

# Test matematico e report HTML
.\gpu-inspector.exe --test --report .\report-test.html --lang it --no-open

# Report JSON con test
.\gpu-inspector.exe --test --json | Set-Content -Encoding utf8 .\report-test.json

# Riepilogo con test nel terminale
.\gpu-inspector.exe --test --summary --lang it

# Demo: nessuna lettura della GPU
.\gpu-inspector.exe --demo --summary --lang it

# Aiuto e versione
.\gpu-inspector.exe -help
.\gpu-inspector.exe --help
.\gpu-inspector.exe --version
```

`--summary` e `--json` sono alternative. `--force` consente di sostituire un report HTML esistente solo quando lo scegli esplicitamente.

## Installazione per l'utente corrente

```powershell
# Simulazione: non cambia file o PATH
.\gpu-inspector.exe --install --dry-run

# Installazione effettiva, offline
.\gpu-inspector.exe --install
```

Apri una nuova finestra PowerShell, poi:

```powershell
gpu-inspector --summary --lang it
gpu-inspector --test --report .\report.html --lang it --no-open
```

Per aggiornare il PATH solo della finestra corrente, senza riaprirla:

```powershell
$env:Path += ";$env:LOCALAPPDATA\Programs\GPUInspector\bin"
```

Il programma viene copiato in una sottocartella con versione e hash sotto `%LOCALAPPDATA%\Programs\GPUInspector\versions`; il comando è in `bin`. Non richiede privilegi di amministratore. Il solo avvio del tool non lo installa.

## Versione grafica

Usa il download Desktop, separato da quello Console:

```powershell
.\GPU-Inspector-Desktop.exe --lang it
```

Puoi semplicemente fare doppio clic sull'eseguibile. Dalla versione shell non viene aperta una finestra grafica.

## Da sorgente / build personale

```powershell
python gpu_cli.py --summary --lang it
python gpu_desktop.py --lang it
python -m pip install -r requirements-build.txt
.\build-windows.ps1 -Edition Both
```

L'installer `--install` funziona sull'eseguibile console Windows compilato; non copia l'interprete Python quando si lavora da sorgente.

## Aspetto della console

```powershell
.\gpu-inspector.exe --summary --lang it --color auto
.\gpu-inspector.exe --summary --lang it --color always
.\gpu-inspector.exe --summary --lang it --plain
```

`auto` usa colori ANSI nei terminali compatibili; `never` li disabilita. JSON rimane senza colori anche con `always`.

## Selettore lingua

```powershell
.\gpu-inspector.exe -language
.\gpu-inspector.exe --languages
.\gpu-inspector.exe --summary --lang it
.\gpu-inspector.exe --report .\report.html --lang zh-Hant --no-open
```

Il menu interattivo propone inglese, italiano e cinese tradizionale. Nella versione Desktop il selettore è in alto a destra nella finestra principale: la lingua scelta aggiorna i testi e determina la lingua del report generato. Durante la generazione il selettore viene temporaneamente disabilitato. Non salva preferenze o identificatori sul PC.
