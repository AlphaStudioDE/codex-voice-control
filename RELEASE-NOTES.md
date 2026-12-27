## Codex Voice Control 0.1.0 Beta 4 · Public beta

[Windows x64](https://github.com/AlphaStudioDE/codex-voice-control/releases/download/v0.1.0-beta.4/Codex.Voice.Control.Setup.exe) · [SHA-256](https://github.com/AlphaStudioDE/codex-voice-control/releases/download/v0.1.0-beta.4/Codex.Voice.Control.Setup.exe.sha256) · [Demo](https://github.com/AlphaStudioDE/codex-voice-control/releases/download/v0.1.0-beta.4/Settings.pl.mp4)

### English

- The settings window gives the animated waveform its own space. Three icons switch between two panels, a sidebar and a compact layout. The desktop overlay and tray controls are unchanged.
- Each built-in chime has a preview drawn from its audio samples. A moving marker shows playback progress. Muted events disable the preview button.
- Press **Ctrl+Tab** or **Ctrl+Shift+Tab** to change sections in the compact or sidebar layout. An asterisk in the title marks unsaved changes. **Ctrl+S** saves them.
- The window keeps its intended width when opened. Long translations and the action buttons fit into narrow windows, including when Windows scales the text.
- This public update includes the Beta 3 changes listed below. Voice activation checks the full phrase. Automatic readback remains enabled by default and cancels a pending return if the target chat changes.

### Polski

- W ustawieniach fala ma własne miejsce. Trzy ikony przełączają między dwoma panelami, menu bocznym i widokiem kompaktowym. Nakładka pulpitu i sterowanie z zasobnika pozostały bez zmian.
- Każdy wbudowany dzwonek ma miniaturę utworzoną z próbek dźwięku. Znacznik pokazuje postęp odsłuchu. Wyciszenie zdarzenia wyłącza przycisk odtwarzania.
- W widoku kompaktowym i bocznym **Ctrl+Tab** i **Ctrl+Shift+Tab** przełączają sekcje. Gwiazdka w tytule oznacza niezapisane zmiany. **Ctrl+S** je zapisuje.
- Okno otwiera się z właściwą szerokością. Długie nazwy i przyciski dopasowują się do wąskiego okna również przy powiększeniu tekstu.
- To wydanie zawiera również opisane poniżej zmiany z Bety 3. Nasłuch sprawdza całą frazę startową. Automatyczny odczyt pozostaje domyślnie włączony i anuluje oczekujący powrót po zmianie czatu docelowego.

## Codex Voice Control 0.1.0 Beta 3 · Local release candidate

### English

- Start commands now require speech and a confident full-phrase match. The listener drops old audio after a long delay and sends a single start request.
- The listener adapts to steady noise at startup. When the recognizer loops over its suggested phrases, it retries once without hints and requires an exact match.
- Readback waits for the voice controls to confirm disconnection. A new call, an expired wait or a changed target cancels the return. A renamed or ambiguous chat cannot receive a readback request. The readback option remains on by default.
- The overlay gets live connection state from the listener. Connection logs have timestamps, command numbers and a size limit.
- Three refreshed layouts share section icons, a readback switch and clearer sound previews. The mouse wheel no longer changes a closed selector.
- The waveform reuses a temporary buffer for each color channel. The visual comparison covered 192 identical frames at eight different widths.
- The installer checks speech assets, bundles source archives for Python-SoXR and tqdm, and restores an active scheduled listener on upgrade. The app uses the current machine's Windows automation bindings.

### Polski

- Start wymaga wykrycia mowy i pewnego dopasowania całej frazy. Po długim opóźnieniu nasłuch pomija stare próbki. Jedna komenda wysyła jedno żądanie połączenia.
- Nasłuch mierzy stały szum już w pierwszej chwili po uruchomieniu. Jeśli model zapętli się na podpowiedziach, program rozpoznaje próbkę jeszcze raz bez nich i sprawdza zgodność całej frazy.
- Odczyt czeka na potwierdzenie rozłączenia. Nowa rozmowa, upływ czasu lub zmiana celu anuluje oczekiwanie. Program pomija czaty ze zmienionym lub niejednoznacznym tytułem. Odczyt pozostaje domyślnie włączony.
- Pasek dostaje stan połączenia bezpośrednio od nasłuchu. Dziennik zawiera czas i numer komendy oraz ma limit rozmiaru.
- Trzy odświeżone układy mają ikony sekcji, przełącznik odczytu i czytelniejsze przyciski odsłuchu. Kółko myszy nie zmienia wyboru na zamkniętej liście.
- Rysowanie fali zużywa mniej czasu procesora. W porównaniu 192 klatek przy ośmiu szerokościach wszystkie piksele zachowały ten sam kolor i przezroczystość.
- Instalator sprawdza pliki mowy, zawiera archiwa źródłowe Python-SoXR i tqdm oraz przywraca aktywny nasłuch z Harmonogramu po aktualizacji. Program ładuje interfejs automatyzacji właściwy dla danego komputera.

## Codex Voice Control 0.1.0 Beta 2

## English

**Automatic readback is enabled by default.** When Codex starts working on a spoken request, Codex Voice Control disconnects voice while Codex continues the task. When the answer is ready, the app reconnects in the same chat and asks Codex to read the answer aloud again.

Turn it off in **Settings → Target chat**. Your stop phrase also cancels a pending reconnection. Automatic readback supports the English and Polish Codex desktop interfaces.

The full cycle was verified in a live Codex chat, including audio playback after reconnecting. Download **Codex.Voice.Control.Setup.exe** for Windows x64.

## Polski

**Automatyczny odczyt jest domyślnie włączony.** Gdy Codex zaczyna pracować nad poleceniem głosowym, Codex Voice Control rozłącza głos, a Codex pracuje dalej. Kiedy odpowiedź jest gotowa, aplikacja wznawia głos w tym samym czacie i prosi Codexa o ponowne przeczytanie odpowiedzi na głos.

Opcję wyłączysz w **Ustawienia → Czat docelowy**. Fraza kończąca anuluje również oczekujące ponowne połączenie. Automatyczny odczyt obsługuje angielski i polski interfejs desktopowego Codexa.

Pełny cykl sprawdziliśmy w rzeczywistym czacie, wraz z odtworzeniem dźwięku po ponownym połączeniu. Pobierz **Codex.Voice.Control.Setup.exe** dla Windows x64.


---

## Codex Voice Control 0.1.0 Beta 1

An independent Windows x64 companion for opening and closing Codex voice chats with spoken commands. It helps you manage your Codex usage allowance by making it easy to close voice between conversations.

- Choose your start and stop phrases, recognition language and target chat.
- See voice activity in a click-through waveform and customize the sound cues.
- Install offline with the bundled local speech model. The installer adds a desktop shortcut and starts the panel at sign-in.

See the [English guide](https://github.com/AlphaStudioDE/codex-voice-control/blob/main/README.md), [polską instrukcję](https://github.com/AlphaStudioDE/codex-voice-control/blob/main/README.pl.md) and [third-party notices](https://github.com/AlphaStudioDE/codex-voice-control/blob/main/THIRD_PARTY_NOTICES.md).
