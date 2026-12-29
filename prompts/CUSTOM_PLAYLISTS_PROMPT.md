# Custom Lightgun Playlists Prompt

Copy and paste this into **Antigravity** (or Claude Code, Codex, Cursor, etc.) and point it at your Batocera `SHARE` share (`\\batocera\share` on Windows SMB or `/userdata` over SSH) to generate franchise and theme playlists tailored to your exact ROM set:

```text
Inspect my Batocera ROM library at /userdata/roms (or \\batocera\share\roms on Windows SMB) and build custom EmulationStation playlists (custom collections) grouped by lightgun franchise and genre.

Rules and requirements:
1. Scan every system folder and its gamelist.xml:
   - Use BOTH the filename and the gamelist.xml <name> (plus MAME/arcade short names like hotd, vcop, timecrs3u, ptblank, lethalen, bbh*, kdeadeye, gunmania, etc.) so arcade ROMs and console/PC/Wine/SquashFS ports all get matched together across every system.
   - Skip hidden games (<hidden>true</hidden>), BIOS/device zips, .bak/.old files, and non-game folders (images, videos, manuals, saves, etc.).
   - Verify every single path actually exists on disk before adding it.

2. Build franchise playlists (only create a playlist if I have at least 2 matching games in my library), including series like:
   - Time Crisis (include Razing Storm / Crisis Zone if present)
   - House of the Dead (arcade, Dreamcast, Chihiro, Lindbergh, Wii, PC remakes, Scarlet Dawn, Overkill)
   - Virtua Cop (Model 2, Saturn, Dreamcast, Chihiro, PS2)
   - Point Blank (Point Blank 1/2/3/X, Gunvari, Ghoul Panic)
   - Lethal Enforcers (1, 2, 3 across arcade, SNES, Genesis, Sega CD, PS1, Konami PC)
   - Big Buck & Hunting (Big Buck Hunter, Deer Hunter, Remington, Buck Fever, Extreme Hunting, Duck Hunt, Clay/Skeet)
   - American Laser Games & FMV (Mad Dog McCree 1/2, Crime Patrol, Drug Wars, Fast Draw Showdown, Last Bounty Hunter, Space Pirates, Who Shot Johnny Rock, Corpse Killer)
   - Operation Wolf (Operation Wolf, Operation Thunderbolt, Operation Tiger across arcade/home systems)
   - Resident Evil (Resident Evil Survivor, Dead Aim, Umbrella/Darkside Chronicles, Gun Survivor 2)
   - Area 51 & Maximum Force
   - Ghost Squad & Operation G.H.O.S.T. / Target Bravo
   - Gunblade NY & L.A. Machineguns
   - Jurassic Park & Dinos
   - Aliens & Terminator
   - Zombies & Horror (HOTD, RE, Vampire Night, Evil Night, Crypt Killer, Silent Hill, Castlevania, Carnevil, Chiller, Beast Busters, Dark Escape, Haunted Museum, etc.)
   - Wild West (Wild Gunman, Mad Dog, Fast Draw, Tin Star, Gunfighter 1/2, Western Heroes, Spaghetti Western, Wild West Shootout, etc.)
   - Movies, TV & Anime Tie-Ins (Aliens, Terminator, Jurassic Park, Star Wars, Die Hard, Ghostbusters, Men in Black, Mission: Impossible, Transformers, Tomb Raider, Rambo, Judge Dredd, Demolition Man, Gundam, Golgo 13, Lupin, etc.)
   - Shooting Galleries & Mini-Games (Point Blank, Ghoul Panic, Mighty Hits, Zero Point, Police Trainer, Hogan's Alley, Shooting Gallery/Range/Master, Reload, Top Shot, Gashaaaan, Music GunGun, NERF, Dead Eye, GunMania, etc.)
   - Modern HD Arcade & PC (TeknoParrot/Wine .wsquashfs, Lindbergh, Chihiro, Namco System 357/ES3, Raw Thrills, Global VR, Konami PC, Taito Type X/X2, UNIS, Sega RingEdge/RingWide/Nu/ALLS/Europa-R, Windows).

3. Show me a preview first before writing any files:
   - List each proposed playlist name, game count, and the games inside it (with system name next to each game).
   - Flag any games that didn't fit a playlist so I can decide if I want extra categories.

4. Once I approve, write the custom collections in Batocera's native format:
   - Save each playlist to:
     /userdata/system/configs/emulationstation/collections/custom-<playlist-name>.cfg
     (Windows SMB: \\batocera\share\system\configs\emulationstation\collections\custom-<playlist-name>.cfg)
   - Plain UTF-8 text, LF line endings (no BOM, no CRLF).
   - One game per line using Batocera's exact relative path format from /userdata:
     ./roms/<system>/<relative_path_to_rom>
   - Sort entries cleanly and remove duplicates.
   - Do NOT overwrite any pre-existing custom-*.cfg files I already have without asking first.
   - Do NOT edit es_settings.cfg while EmulationStation is running (ES overwrites it on exit). Instead, tell me how to enable the new playlists under Main Menu -> Game Collection Settings -> Custom Game Collections.

5. After writing the files, verify that every single line in every generated .cfg points to a real existing ROM on disk and report the final count per playlist.
```
