# Codex Voice Control

[English](README.md) · [Zmiany w Becie 4](https://github.com/AlphaStudioDE/codex-voice-control/releases/tag/v0.1.0-beta.4) · [Pobierz dla Windows x64](https://github.com/AlphaStudioDE/codex-voice-control/releases/download/v0.1.0-beta.4/Codex.Voice.Control.Setup.exe)

![Wielowarstwowa fala głosu w odcieniach błękitu i fioletu](assets/voice-wave.png)

**Miej głos Codexa pod ręką bez zostawiania otwartej rozmowy przez cały dzień.**

Aplikacja powstała, żeby oszczędzać limit użycia Codexa. Czeka lokalnie na Twoją frazę, więc możesz otworzyć połączenie na czas rozmowy i zakończyć je poleceniem głosowym. Głos w aplikacji desktopowej jest rozliczany za czas z tej samej puli co zadania Codexa. Zamykając połączenie między rozmowami, skracasz czas w trybie głosowym. Model wykonujący zadanie ma osobną stawkę za tokeny. [Rozliczanie głosu w dokumentacji OpenAI](https://learn.chatgpt.com/docs/pricing#how-much-does-voice-cost)

Codex Voice Control to niezależna aplikacja dla Windows. Ustaw własne komendy głosowe, wybierz czat i używaj Codexa głosem, gdy masz ręce zajęte. Wąska nakładka u góry ekranu pokazuje stan rozmowy i reaguje na głos. Kliknięcia przechodzą przez nią do aplikacji pod spodem.

## Co możesz ustawić

- **Frazy startu i zakończenia.** Dodaj po kilka fraz i wybierz język rozpoznawania niezależnie od języka menu. Rozpoznawanie komend odbywa się lokalnie.
- **Czat docelowy.** Użyj ostatnio otwartego czatu albo wskaż konkretną rozmowę w ustawieniach. Zobacz ograniczenie wersji testowej poniżej.
- **Nakładkę i dźwięki.** Fala zmienia kolor w zależności od stanu rozmowy. Dźwięki połączenia, rozłączenia i gotowej odpowiedzi ustawisz osobno.
- **Powiadomienia MCP.** Opcjonalna integracja pozwala Codexowi zasygnalizować zakończenie zadania, również gdy rozmowa głosowa jest zamknięta.

## Ustawienia

![Domyślny widok kompaktowy z wyborem dźwięków](assets/compact-pl.png)

Trzy ikony w prawym górnym rogu przełączają między widokami [Dwa panele](assets/settings-pl.png), [Menu boczne](assets/sidebar-pl.png) i domyślnym widokiem kompaktowym. Najedź na ikonę, żeby zobaczyć nazwę układu. W widoku kompaktowym i bocznym skróty **Ctrl+Tab** i **Ctrl+Shift+Tab** przełączają sekcje. Zmiana układu zachowuje wpisane dane. Gwiazdka w tytule oznacza niezapisane zmiany. Zapisz je skrótem **Ctrl+S**.

W sekcji **Dźwięki** naciśnij przycisk odtwarzania obok zdarzenia, żeby usłyszeć sygnał. Miniatura pokazuje, jak zmienia się głośność wbudowanego dzwonka. Podczas odsłuchu przesuwa się po niej znacznik.

[Obejrzyj ośmiosekundowy podgląd z dźwiękiem](https://github.com/AlphaStudioDE/codex-voice-control/releases/download/v0.1.0-beta.4/Settings.pl.mp4) · [Raport z testów](AUDIT.md)

## Automatyczny odczyt

**Automatyczny odczyt jest domyślnie włączony.** Gdy Codex zaczyna pracować nad poleceniem głosowym, Codex Voice Control rozłącza głos, a Codex pracuje dalej. Kiedy odpowiedź jest gotowa, aplikacja wznawia głos w tym samym czacie i prosi Codexa o ponowne przeczytanie odpowiedzi na głos.

Opcję wyłączysz w **Ustawienia → Czat docelowy**. Fraza kończąca anuluje również oczekujące ponowne połączenie. Automatyczny odczyt obsługuje angielski i polski interfejs desktopowego Codexa.

Przed odczytem aplikacja sprawdza identyfikator czatu, tytuł i numer odpowiedzi. Otwarcie nowej rozmowy, zmiana celu, przerwanie zadania lub upływ 20 minut anuluje powrót. Gdy nie uda się potwierdzić rozłączenia, ponowne otwarcie pozostaje w Twoich rękach. Prośba o odczyt zużywa limit tak jak inne wiadomości w Codexie.

## Lokalne sterowanie głosem

W menu zasobnika możesz wstrzymać nasłuch niezależnie od widoczności paska. Wypowiedz całą frazę startową jako osobne zdanie. Aplikacja sprawdza lokalnie obecność mowy i pewność rozpoznania. Jedna komenda wysyła najwyżej jedno żądanie połączenia. Jeśli nie słyszysz sygnału, sprawdź stan czatu przed powtórzeniem frazy. Przy rozłączeniu obowiązuje łagodniejszy próg.

Dziennik zawiera czas zdarzenia, numer dopasowanej frazy i nazwę mikrofonu. Nasłuch nie zapisuje w nim transkrypcji ani treści powiadomień MCP. Starsze wpisy mogą zawierać prywatne dane. Przejrzyj je przed udostępnieniem.

## Pierwsze uruchomienie

1. Jeśli jeszcze nie masz aplikacji, pobierz instalator z [wydań na GitHubie](https://github.com/AlphaStudioDE/codex-voice-control/releases). Potrzebujesz 64-bitowego Windowsa, mikrofonu i aplikacji Codex z dostępem do rozmów głosowych.
2. Otwórz Codex Voice Control ze skrótu na pulpicie. W menu ikony obok zegara wybierz **Ustawienia**, ustaw język oraz frazy i włącz nasłuch.
3. Wybierz czat w Codexie. W polskiej konfiguracji powiedz **„Friday, jesteś?”**. Po połączeniu mów normalnie. Rozmowę zakończ słowami **„bez odbioru”**.

Instalator zawiera lokalny model mowy i środowisko uruchomieniowe. Panel uruchamia się po instalacji i przy logowaniu do Windows. Połączenia głosowe obsługuje Codex zgodnie z dostępnością funkcji na Twoim koncie.

## Status wersji testowej

Beta 4 to wersja testowa dla Windows bez podpisu cyfrowego. Na [stronie wydania](https://github.com/AlphaStudioDE/codex-voice-control/releases/tag/v0.1.0-beta.4) znajdziesz instalator i jego sumę kontrolną SHA-256. Aktualizacja zachowuje zapisane frazy i preferencje. [Zobacz, co zmieniło się od Bety 2](RELEASE-NOTES.md).

Sprawdziliśmy, że zadanie uruchomione przez Harmonogram Windows otwiera wybrany czat także bez wpisu Codexa w `PATH`. Żeby fraza połączyła głos, aplikacja desktopowa Codex musi udostępniać rozmowę głosową w danym czacie.

Codex Voice Control jest niezależnym projektem AlphaStudioDE. Nazwa Codex określa aplikację, z którą współpracuje.

[Licencja MIT](LICENSE) · [Licencje i źródła bibliotek](THIRD_PARTY_NOTICES.md)

## Rozwijanie aplikacji

Kod aplikacji jest w [app/](app/) i jest dostępny na [licencji MIT](LICENSE). Zgłoszenia i pull requesty są mile widziane. Zgłaszając błąd, podaj wersję Windows i Codexa, kroki do odtworzenia oraz przydatne fragmenty logów po usunięciu danych prywatnych.

Na Windows x64 z zainstalowanym `uv` otwórz PowerShell w katalogu repozytorium i wykonaj:

```powershell
cd app
.\Przygotuj.cmd
.\.venv\Scripts\pythonw.exe .\windowed.pyw panel
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
```

Skrypt przygotowuje zależności Pythona i pobiera lokalny model mowy. Panel znajdziesz w zasobniku Windows. Wymagania i polecenia do budowy znajdziesz w [instrukcji budowania instalatora](BUILD.md).
