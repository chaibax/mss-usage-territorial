#!/bin/sh
# Assemble les seuls composants du Système de design de l'État utilisés par la page.
#   sh scripts/build_dsfr.sh <dossier dist du paquet @gouvfr/dsfr>
# (npm pack @gouvfr/dsfr --ignore-scripts, puis tar xzf). Version en place : 1.15.4.
set -e
D="$1"; O="$(dirname "$0")/../site/dsfr"
mkdir -p "$O/css" "$O/fonts"
{ cat "$D/core/core.main.min.css" "$D/scheme/scheme.min.css"   # scheme : couleurs du thème sombre
  for c in link button input select badge breadcrumb notice skiplink; do cat "$D/component/$c/$c.main.min.css"; done
} | sed -E 's#,url\(\.\./fonts/[A-Za-z_-]+\.woff\) format\("woff"\)##g; s#/\*\# sourceMappingURL[^*]*\*/##g; s#\.\./\.\./icons/#../icons/#g' > "$O/css/dsfr.css"
for f in Regular Medium Bold Regular_Italic; do cp "$D/fonts/Marianne-$f.woff2" "$O/fonts/"; done
# Icônes : celles que la feuille de style référence, plus celles de la page
{ grep -oE '\.\./icons/[a-z]+/[A-Za-z0-9-]+\.svg' "$O/css/dsfr.css" | sed 's#\.\./icons/##'
  for i in system/search-line arrows/arrow-down-s-line; do echo "$i.svg"; done
} | sort -u | while read -r i; do mkdir -p "$O/icons/$(dirname "$i")"; cp "$D/icons/$i" "$O/icons/$i"; done
cp "$D/../LICENSE.md" "$O/LICENSE.md"
