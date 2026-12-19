<p align="center">
  <img src="logo.png" alt="PZ Backup Manager" width="270">
</p>

<h1 align="center">PZ Backup Manager</h1>

<p align="center">
  <strong>Proteggi le tue partite. Riprendi la tua sopravvivenza.</strong><br>
  Gestore indipendente dei salvataggi Sandbox di Project Zomboid<br>
  Windows • Steam Deck / SteamOS • Linux
</p>

<p align="center">
  <a href="https://github.com/daxbe/PZ-Backup-Manager/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/daxbe/PZ-Backup-Manager?label=release"></a>
  <a href="https://github.com/daxbe/PZ-Backup-Manager/actions/workflows/tests.yml"><img alt="Tests" src="https://github.com/daxbe/PZ-Backup-Manager/actions/workflows/tests.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/daxbe/PZ-Backup-Manager/actions/workflows/windows-build.yml"><img alt="Windows build" src="https://github.com/daxbe/PZ-Backup-Manager/actions/workflows/windows-build.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-green"></a>
  <a href="https://github.com/daxbe/PZ-Backup-Manager/releases"><img alt="Release downloads" src="https://img.shields.io/github/downloads/daxbe/PZ-Backup-Manager/total"></a>
</p>

<p align="center">
  <a href="README.md">English</a> · <a href="README.it.md">Italiano</a>
</p>

<p align="center">
  <a href="https://github.com/daxbe/PZ-Backup-Manager/releases/latest"><img alt="Scarica l’ultima versione" src="https://img.shields.io/badge/SCARICA-ULTIMA_VERSIONE-b52d29?style=for-the-badge"></a>
</p>

PZ Backup Manager crea copie indipendenti delle partite Sandbox locali e permette di ripristinarle con il nome originale. L'interfaccia si apre nel browser predefinito e funziona in locale, senza servizi cloud, account o pacchetti Python aggiuntivi.

## Download

| Piattaforma | Pacchetto | Requisiti |
|---|---|---|
| Windows x64 | [Release Windows](https://github.com/daxbe/PZ-Backup-Manager/releases/latest) — ZIP di distribuzione o EXE autonomo | Browser; Python incluso |
| Steam Deck / SteamOS | [Ultima Release](https://github.com/daxbe/PZ-Backup-Manager/releases/latest) — Source code (zip) | Python 3.10+ e browser |
| Linux | [Ultima Release](https://github.com/daxbe/PZ-Backup-Manager/releases/latest) — Source code (zip) | Python 3.10+ e browser |

> [!IMPORTANT]
> Prima di creare o ripristinare copie, esci dalla partita e torna al menu principale di Project Zomboid oppure chiudi il gioco. Non entrare in partita fino alla fine dell'operazione.

## Funzionalità

- Interfaccia italiana e inglese, lingua memorizzata.
- Percorso delle partite Sandbox e dei backup personalizzabile, anche su disco esterno.
- Creazione, ripristino, rinomina ed eliminazione dei backup manuali.
- Backup di sicurezza automatico prima di sostituire una partita.
- Sezione separata e richiudibile per le copie di sicurezza, con eliminazione singola o collettiva previa conferma.
- Elenchi ad altezza fissa, barre di scorrimento, progresso e spazio disponibile.
- Compatibilità con i backup e i metadati delle versioni 1.x.
- Servizio locale con token di accesso per la singola sessione.

## Requisiti

Python 3.10 o successivo (consigliati 3.10–3.13) solo per la versione sorgente, un browser predefinito, spazio disco sufficiente e una partita Sandbox locale. Python può essere installato da [python.org](https://www.python.org/downloads/) oppure dal gestore della distribuzione Linux.

**Per Windows:** scarica l’eseguibile autonomo x64 dalla sezione [Releases](https://github.com/daxbe/PZ-Backup-Manager/releases/latest). L’EXE incorpora Python: non serve installarlo. La versione sorgente richiede Python.

## Installazione e avvio

### Windows

**Versione autonoma:** scarica `PZBackupManager.exe` dalle Releases e avvialo con doppio clic. Non serve Python; occorre soltanto un browser predefinito. Il file è senza firma digitale: usa solamente la release pubblicata da una fonte attendibile.

**Versione sorgente:** estrai tutto lo ZIP, poi avvia `start_windows.bat` con doppio clic.

In alternativa, dal terminale:

```powershell
py -3 manager.py
```

Se non hai il launcher Python, usa `python manager.py`.

### SteamOS / Linux

Apri un terminale nella cartella estratta:

```bash
bash start_linux.sh
```

Per creare anche il collegamento nel menu delle applicazioni e, se presente, sul Desktop:

```bash
bash install.sh
```

Non servono privilegi di amministratore. Prima di aggiornare una versione precedente, premi **Chiudi gestore** nella sua interfaccia. L'installatore non sovrascrive i file di un'istanza attiva.

## Creare l’EXE Windows autonomo

**Su GitHub, senza avere Python installato sul tuo PC:**

1. Carica nel repository tutti i sorgenti, compresa la cartella nascosta `.github`.
2. Apri **Actions → Build Windows standalone executable → Run workflow**.
3. Una volta superati i test, scarica l’artifact **PZBackupManager-Windows-x64**.
4. Per pubblicare automaticamente una release, carica il tag `v2.1.0`. Il workflow crea l’EXE su un runner Windows, lo verifica con backup/ripristino reali di file di prova e allega i file alla Release se i test passano.

**Sul tuo PC Windows x64:** installa Python 3.12 x64 solo sulla macchina di compilazione e avvia `build_windows.bat`. Troverai il file `dist/PZBackupManager.exe` e lo ZIP di distribuzione con licenze e checksum SHA-256. Gli utenti dell’eseguibile non devono installare Python.

## Impostazioni

Premi **Impostazioni**, seleziona *Italiano* o *English*, inserisci percorsi assoluti e premi **Salva**.

| Sistema | Partite Sandbox | Backup |
|---|---|---|
| Windows | `%USERPROFILE%\Zomboid\Saves\Sandbox` | `%USERPROFILE%\Zomboid\Backup` |
| Steam Deck | `/home/deck/Zomboid/Saves/Sandbox` | `/home/deck/Zomboid/Backup` |
| Linux | `~/Zomboid/Saves/Sandbox` | `~/Zomboid/Backup` |

Per installazioni personalizzate o Proton, indica il percorso effettivo della cartella Sandbox. Le cartelle partite e backup devono essere separate e non annidate. Il nuovo percorso dei backup viene creato se necessario. Cambiare percorso non sposta né cancella i backup esistenti: per rivederli seleziona di nuovo la cartella precedente.

Le preferenze sono salvate in `%LOCALAPPDATA%\PZBackupManager\settings.json` su Windows e in `~/.config/pz-backup-manager/settings.json` (oppure sotto `$XDG_CONFIG_HOME`) su Linux. Se un disco esterno diventa indisponibile e l'avvio fallisce, ricollegalo oppure, a gestore chiuso, rinomina il file delle preferenze in `settings.json.old`. Verranno ripristinati i percorsi predefiniti senza cancellare i backup.

## Utilizzo

1. Esci dalla partita e rimani nel menu principale oppure chiudi il gioco. Il programma non controlla il processo di Project Zomboid.
2. Seleziona una partita e premi **Crea backup**.
3. Seleziona una copia e premi **Ripristina**. Una partita esistente viene prima conservata automaticamente in un backup di sicurezza.
4. **Rinomina** cambia soltanto il nome visibile di un backup manuale, non la cartella fisica o il nome originale della partita.
5. Espandi **Backup di sicurezza** per gestire le copie automatiche. **Elimina tutti** cancella solo quelle di sicurezza, non le partite o i backup manuali.
6. Premi **Chiudi gestore** per arrestare il programma locale.

Non avviare partite durante le operazioni. Per salvataggi importanti conserva anche una copia su un altro supporto. In caso di interruzione, controlla il contenuto delle eventuali cartelle temporanee/nascoste prima di eliminarle. Non modificare i file `backup.json` manualmente.

## Test e pubblicazione

Esegui `python test_manager.py` su Windows o `python3 test_manager.py` su Linux. I test utilizzano directory temporanee isolate.

Il workflow GitHub Actions incluso esegue i test su Windows e Ubuntu con Python 3.10 e 3.12. La Release v2.1.0 è stata compilata e pubblicata mediante GitHub Actions, che ha superato anche il test automatico dell’EXE su un runner Windows. La verifica manuale su un PC Windows è ancora da effettuare.

## Supporto e contributi

- [Segnala un problema o suggerisci una funzionalità](https://github.com/daxbe/PZ-Backup-Manager/issues).
- Indica versione del programma, sistema operativo, versione del gioco e passaggi per riprodurre il problema. Non pubblicare dati personali o salvataggi privati.
- I contributi sono benvenuti tramite pull request.
- Consulta il [changelog](CHANGELOG.md) e le [versioni pubblicate](https://github.com/daxbe/PZ-Backup-Manager/releases).

## Licenza e affiliazione

Lo strumento non è affiliato o approvato da The Indie Stone o Valve. L’artwork survival fornito è utilizzato nell’icona del programma e nella favicon, mentre il titolo dell’interfaccia rimane testuale. Il codice è distribuito con [licenza MIT](LICENSE), Copyright (c) 2026 Daniele Besi. Consulta [le note sulle licenze di terze parti](THIRD_PARTY_NOTICES.md).
