"""Control identifiers map to Italian and English help text."""
HELP = {
    "audio_device": ("Instrada l’audio al dispositivo scelto. Se scollegato, usa l’uscita di sistema.", "Route audio to this device. Fall back to the system output if disconnected."),
    "normalize": ("Riduce gli sbalzi di volume tramite FFmpeg. Aumenta il carico CPU.", "Reduce volume changes with FFmpeg. Uses additional CPU."),
    "replaygain": ("Regola il livello usando i tag ReplayGain del brano o dell’album.", "Adjust levels using track or album ReplayGain tags."),
    "gapless_audio": ("Mantiene aperta l’uscita tra brani compatibili per ridurre le pause.", "Keep the output open between compatible tracks to reduce gaps."),
    "audio_spdif": ("Invia flussi compressi al ricevitore compatibile. Può escludere volume ed effetti.", "Send encoded streams to a compatible receiver. May bypass volume and effects."),
    "hwdec": ("Automatico usa i decoder GPU compatibili di mpv. La copia trasferisce i fotogrammi in RAM. La decodifica software usa più CPU.", "Automatic uses compatible mpv GPU decoders. Copy modes transfer frames to RAM. Software decoding uses more CPU."),
    "target_trc": ("Imposta la curva di luminosità di uscita. BT.1886 è per schermi SDR.", "Set the output transfer curve. BT.1886 targets SDR displays."),
    "tone_mapping": ("Adatta le alte luci HDR allo schermo SDR. Il costo GPU dipende dall’algoritmo.", "Map HDR highlights to SDR. GPU cost varies by algorithm."),
    "video_sync": ("Sincronizza con audio o schermo. La seconda modalità può saltare fotogrammi.", "Sync to audio or display. Display sync may drop frames."),
    "video_aspect_override": ("Forza le proporzioni del video e può deformare l’immagine.", "Override the video aspect ratio. This can stretch the picture."),
    "sub_visibility": ("Mostra la traccia sottotitoli selezionata se presente.", "Display the selected subtitle track when available."),
    "resume": ("Recupera brano e posizione dell’ultima sessione locale.", "Restore the last local track and playback position."),
    "autoplay": ("Riproduce subito il file ripristinato all’avvio.", "Start playing the restored file immediately on launch."),
    "scroll_titles": ("Scorre solo i titoli che non entrano nella riga del player.", "Scroll only titles that overflow the player row."),
    "language": ("Cambia subito la lingua dell’interfaccia e salva la scelta.", "Change the interface language immediately and remember it."),
    "tray": ("Mostra i comandi nell’area di notifica dei desktop compatibili.", "Show controls in the system tray on supported desktops."),
    "notifications": ("Mostra il brano corrente tramite l’icona di sistema.", "Show the current track through the tray icon."),
    "online_covers": ("Invia metadati a MusicBrainz per cercare le copertine mancanti.", "Send metadata to MusicBrainz to find missing covers."),
    "startup_check": ("Contatta GitHub all’avvio per cercare versioni più recenti.", "Contact GitHub at startup to check for newer releases."),
    "beta_channel": ("Beta include le release candidate. Stable mostra solo versioni definitive.", "Beta includes release candidates. Stable shows only final releases."),
    "skin": ("Cambia il layout e richiama i suoi colori salvati.", "Switch layouts and recall the saved colors for this skin."),
    "fade": ("Rende traslucida la scocca mantenendo opachi testo e copertina.", "Make the shell translucent while keeping text and artwork opaque."),
    "saved": ("Applica i colori salvati. Le combinazioni personali ricordano anche la skin.", "Apply saved colors. Custom presets also restore the skin."),
    "folders": ("Scegli una cartella per l’importazione o la rimozione dall’elenco.", "Select a folder to import or remove from the list."),
    "video_folders": ("Scegli una cartella della libreria video. I file restano sul disco.", "Select a video library folder. Files remain on disk."),
    "Fine": ("Chiude le impostazioni. Le modifiche sono già salvate.", "Close settings. Changes have already been saved."),
    "Salva combinazione…": ("Salva i colori correnti con un nome nuovo o aggiorna una combinazione.", "Save current colors under a new name or update a preset."),
    "Rinomina": ("Cambia il nome della combinazione personale selezionata.", "Change the name of the selected custom preset."),
    "Elimina": ("Rimuove la combinazione salvata dopo conferma.", "Remove the saved preset after confirmation."),
    "Ripristina preset": ("Riapplica i colori predefiniti selezionati.", "Reapply the selected factory colors."),
    "Ripristina questa skin": ("Rimuove le modifiche alla skin corrente senza eliminare le combinazioni.", "Reset this skin without deleting saved presets."),
    "Importa combinazione…": ("Legge colori e skin da un file JSON e li applica subito.", "Load colors and skin from JSON and apply immediately."),
    "Esporta combinazione…": ("Scrive skin e colori correnti in un file JSON condivisibile.", "Save current skin and colors to a shareable JSON file."),
    "Rimuovi dall’elenco": ("Esclude la cartella dalla libreria senza cancellare i file.", "Exclude the folder from the library without deleting files."),
    "Importa nella playlist attiva": ("Aggiunge i file audio della cartella alla playlist attiva.", "Add audio files from this folder to the active playlist."),
    "Scansiona e aggiorna Video": ("Ricerca video e miniature nelle sottocartelle. Può richiedere CPU e disco.", "Find videos and thumbnails in subfolders. Can use CPU and disk bandwidth."),
    "Controlla aggiornamenti": ("Consulta su GitHub le note dell’ultima versione del canale.", "Check GitHub for the latest release notes on this channel."),
    "Informazioni": ("Mostra versione, licenza e crediti di DrakoWave.", "Show DrakoWave version, license and credits."),
}
for key in ("Aggiungi cartella…", "Aggiungi cartella video…"):
    HELP[key] = ("Include una cartella nelle scansioni della libreria.", "Include a folder in library scans.")
for key in ("alang", "slang"):
    HELP[key] = ("Codici lingua separati da virgole in ordine di preferenza dal prossimo file.", "Comma-separated language codes in priority order, starting with the next file.")
for key, hz in (("bass", 100), ("mid", 1000), ("high", 8000)):
    HELP[key] = (f"Regola il guadagno a {hz} Hz. Valori elevati possono distorcere.", f"Adjust gain at {hz} Hz. High gain may distort audio.")
