#!/usr/bin/env bash
# Crea el keystore de release de Nexora TV y el archivo keystore.properties
# que lee app/build.gradle.kts. Los dos quedan fuera de git (.gitignore).
#
#   ./tools/generate_keystore.sh                 # nexora-release.jks, alias nexora
#   ./tools/generate_keystore.sh mi.jks miAlias
#
# Guarda el .jks y la contrasena en un lugar seguro: sin ese archivo no se pueden
# publicar actualizaciones de la app en Google Play.
set -euo pipefail

KEYSTORE="${1:-nexora-release.jks}"
ALIAS="${2:-nexora}"

if [ -f keystore.properties ]; then
    echo "keystore.properties ya existe. Borralo si quieres regenerar la firma."
    exit 1
fi

if ! command -v keytool >/dev/null 2>&1; then
    echo "Falta keytool. Instala un JDK 17 (por ejemplo: apt install openjdk-17-jdk)."
    exit 1
fi

read -r -s -p "Contrasena del keystore (minimo 6 caracteres): " PASS
echo
read -r -s -p "Repite la contrasena: " PASS2
echo
if [ "$PASS" != "$PASS2" ]; then
    echo "Las contrasenas no coinciden."
    exit 1
fi
if [ "${#PASS}" -lt 6 ]; then
    echo "La contrasena debe tener al menos 6 caracteres."
    exit 1
fi

keytool -genkeypair \
    -keystore "$KEYSTORE" \
    -alias "$ALIAS" \
    -keyalg RSA \
    -keysize 4096 \
    -validity 10000 \
    -storepass "$PASS" \
    -keypass "$PASS" \
    -dname "CN=Nexora TV, O=Nexora TV, C=MX"

cat > keystore.properties <<EOF
storeFile=$KEYSTORE
storePassword=$PASS
keyAlias=$ALIAS
keyPassword=$PASS
EOF

echo
echo "Listo: $KEYSTORE y keystore.properties creados."
echo "Ahora: ./gradlew assembleRelease"
echo "Guarda $KEYSTORE fuera del repositorio y no lo pierdas."
