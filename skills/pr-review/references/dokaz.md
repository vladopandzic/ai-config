# Dokaz nalaza

Perspektiva vraća nalaz, ne sumnju. Svaki **med i high** izlazi iz perspektive s jednim od ova dva dokaza. Bez njih nije
nalaz, nego pitanje autoru (low) ili ništa.

## 1. Izvršeni dokaz (gdje je izvediv)
Crveni test, mutant, repro ili mjerenje, kako ga opisuje lens. Uvijek prvi izbor.

## 2. Trag kroz kod (kad test nije izvediv)
Hardver, bus, WPF dijalog, vanjski server, spor build: posljedica se dokazuje lancem kroz pravi kod.

- Svaki korak lanca je `fajl:linija @ sha` koji si pročitao: od linije u PR-u, preko svakog pozivatelja ili pozvanog, do
  mjesta gdje nastaje posljedica. Kod iz submodula i paketa čitaš na pinu ili verziji iz PR heada (submodul:
  `git ls-tree <head> <put>`; paket: izvor ili XML dokumentacija te verzije).
- Za tvrdnju "prije je bilo X" isti lanac na bazi PR-a.
- Ne zaključuj po imenima metoda i polja. Ako lanac negdje ne možeš pročitati, tamo je kraj dokaza i tvrdnja iza toga ne
  ide u nacrt.

## Prije nego vratiš nalaz: pokušaj ga pobiti
- Koji točan ulaz ili stanje okida posljedicu? Postoji li to stanje danas, s ovim kodom?
- Ovisi li posljedica o nečemu drugom što je i samo krivo ili nedovršeno (parametar koji se ne šalje, metoda koja baca
  `NotImplementedException`, feature flag)? Tada posljedica danas ne nastaje: napiši je uvjetno ("kad se X popravi, onda…")
  i spusti severity.
- Svaka rečenica nacrta mora biti pokrivena dokazom. Rečenicu koju dokaz ne pokriva (npr. "s ovim fixom i Y prolazi", a
  Y u fix diffu nema) makni ili napiši kao prijedlog.

## Oznaka u nalazu
- Izvršeni dokaz: kako ga lens označava (`✅ potvrđeno (crveni test pao)` …), sa stvarnim outputom.
- Trag kroz kod: `🔍 provjereno u kodu` i popis `fajl:linija @ sha` lanca. U `findings.json` to je `proof.status: "code"`
  i `proof.evidence`.
- `⚠️ nije verificirano` smije imati samo low.
