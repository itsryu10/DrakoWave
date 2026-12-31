# Diagnosi su Plasma Wayland, 31 dicembre 2026

Prima della modifica, d75918f, sessione KWin, libmpv reale. Avviare con
WAYLAND_DEBUG=client e QT_QPA_PLATFORM=wayland, cambiare le quattro skin
in modalità compatta ed estesa e alternare trasparenza 0 e 76/255.
Non pubblicare il log grezzo della sessione.

La finestra raster #46 ha 8 bit alpha e buffer wl_shm ARGB8888.
Il paintEvent cancella la regione sporca con Source e disegna la scocca
con SourceOver, senza maschere. grab() verifica quel disegno ma non la
composizione. Nel protocollo #49 è una subsurface di #46 e dichiara a
KWin set_opaque_region sull'intero rettangolo (420×620, 340×752,
252×688, 820×180 e fino a 820×740 nel test). Anche la barra crea #89.
Il compositore può quindi ignorare lo sfondo anche dove servirebbe alpha.
Questo spiega la perdita della trasparenza e il rischio di angoli neri
con lo stesso difetto, senza stabilire una causalità fra i due sintomi.

La creazione nativa anticipata con video.winId() serve al contesto
OpenGL di libmpv prima del caricamento. Qt promuove anche i fratelli.
Il vincolo introdotto in 3d55139 non è più presente all'avvio.
Prova A/B prima della modifica, aggiungendo solo
AA_DontCreateNativeWidgetSiblings prima di QApplication nel programma
di prova e mantenendo AA_ShareOpenGLContexts. Da 7–8 widget discendenti
con handle a uno (video), zero get_subsurface nei 16 passaggi. Anche
xcb mantiene un solo handle discendente. Nessun cambio globale o
disattivazione GL. Questa prova riproduce il conflitto di composizione,
non misura ogni fotogramma finale emesso da KWin.
