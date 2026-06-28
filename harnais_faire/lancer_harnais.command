#!/bin/bash
# Double-cliquable sur Mac (ou : bash lancer_harnais.command)
# Lance le harnais sur le bac à sable de test, en restant dans CE dossier.

cd "$(dirname "$0")" || exit 1

# Crée le bac à sable s'il n'existe pas encore
mkdir -p "_bac_a_sable_harnais"

echo "Vérification d'Ollama..."
if ! command -v ollama >/dev/null 2>&1; then
  echo "⚠️  Ollama n'est pas trouvé. Installe-le et lance 'ollama serve' d'abord."
fi

echo "Lancement du harnais sur le bac à sable de test."
echo "(Tape 'quitter' pour sortir.)"
echo ""

python harnais_ollama.py --dossier "./_bac_a_sable_harnais"
