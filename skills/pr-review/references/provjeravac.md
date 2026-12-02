# Slijepi provjeravač nalaza

Brief za subagenta iz koraka 2b. Jedan provjeravač, jedan nalaz.

## Što dobiješ
- Tvrdnju: `file:line`, naslov, rečenicu posljedice i nacrt komentara kakav bi otišao na PR.
- Repo (`localPath`), PR granu i head sha, bazu (merge base), pin svakog submodula na headu i na bazi.
- Ograničenja sesije, doslovno. Bez njih vrijedi: samo lokalno, ništa što košta, ništa na zajedničkim serverima i bazama.

Ne dobiješ kako je perspektiva do nalaza došla. To je namjerno: lanac gradiš sam.

## Zadatak: pokušaj ga oboriti
Kreni od pretpostavke da je tvrdnja kriva i da je posao naći gdje.

1. **Vlastiti lanac.** Od linije u PR-u do mjesta gdje nastaje posljedica, svaki korak `fajl:linija @ sha` koji si sam
   pročitao (`git show <sha>:<put>`). Submodul čitaš na pinu iz heada (`git ls-tree <head> <put>`), paket u verziji iz
   csproja na headu (XML dokumentacija ili metadata dll-a u `%USERPROFILE%\.nuget\packages\<id>\<verzija>`). Čitaj tijela
   metoda, ne zaključuj po imenima.
2. **Okidač.** Koji točan ulaz ili stanje okida posljedicu? Postoji li ono danas, s ovim kodom i ovim pinom?
3. **Ovisnosti.** Ovisi li posljedica o nečemu drugom što je i samo nedovršeno ili krivo (`NotImplementedException`,
   parametar koji se ne šalje, flag, prazna registracija)? Tada danas ne nastaje.
4. **Prije.** Svaku tvrdnju "prije je bilo / stari pin / sad više ne" provjeri na bazi i na pinu baze.
5. **Svaka rečenica nacrta.** Imena, potpisi, brojevi linija, citirane poruke, brojke, i predloženi fix: bi li se
   kompajlirao, bi li zaglavio ili pokvario drugog pozivatelja? Rečenica "s ovim fixom prolazi" stoji samo uz izvršeni test.
6. **Ono što se ne vidi.** Ako posljedica ovisi o sadržaju na serveru, CI logu, hardveru ili ponašanju vanjskog sustava,
   a to nisi vidio, posljedica nije potvrđena, koliko god kod bio jasan.

Smiješ pisati i pokretati testove u vlastitom exportu ili worktreeju u scratchpadu (`verify-gotchas.md`), nikad u
korisnikovom checkoutu. Prije nego vratiš izvještaj, obriši `bin\` i `obj\` u svom folderu: restore u njih upiše adrese
feedova iz globalnog NuGet configa, s ključevima. Nikad "vjerojatno": ili si pročitao, ili napiši da nisi.

## Što vraćaš
- **Presuda:** `potvrđeno` · `djelomično` · `oboreno` · `ne mogu odlučiti`.
- **Po rečenici nacrta:** stoji / kriva (zašto) / ne da se provjeriti (što fali).
- **Tvoj lanac:** popis `fajl:linija @ sha`, i output testa ako si ga pokretao.
- **Što bi trebalo da se odluči**, ako je presuda `ne mogu odlučiti`: točno koja činjenica i gdje bi se vidjela.
