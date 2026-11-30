# Transformer un script Python en .exe (Windows)

Guide pour créer un exécutable que **n'importe qui peut lancer d'un double-clic**, sans installer Python ni aucune dépendance. Les exemples utilisent le projet `photo.py` (Tkinter + OpenCV + Pillow + NumPy).

---

## 1. Principe

**PyInstaller** regroupe dans un seul fichier :

- ton script,
- l'interpréteur Python,
- toutes les bibliothèques utilisées (OpenCV, NumPy, Pillow, Tkinter…).

L'utilisateur final n'a donc **rien à installer**.

> ⚠️ PyInstaller ne fait **pas de cross-compilation** : pour obtenir un `.exe`, il faut compiler **sur Windows**. Pour un exécutable Mac ou Linux, il faut compiler sur Mac ou Linux.

---

## 2. Méthode rapide (le script `build_exe.bat`)

1. Installe Python depuis <https://www.python.org/downloads/> et **coche « Add python.exe to PATH »**.
2. Place `photo.py` et `build_exe.bat` dans le même dossier.
3. Double-clique sur `build_exe.bat`.
4. Récupère `dist\PhotoEffets.exe`.

---

## 3. Méthode manuelle (ligne de commande)

Ouvre un terminal (PowerShell ou cmd) dans le dossier du projet :

```bat
py -m pip install --upgrade pip
py -m pip install pyinstaller opencv-python pillow numpy

py -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --name PhotoEffets ^
    --collect-data cv2 ^
    photo.py
```

Le résultat se trouve dans `dist\PhotoEffets.exe`.

> En PowerShell, remplace le `^` de fin de ligne par un accent grave `` ` ``, ou mets tout sur une seule ligne.

### Les options expliquées

| Option | Rôle |
|---|---|
| `--onefile` | Produit **un seul** `.exe` (pratique à partager, démarrage un peu plus lent). |
| `--onedir` | Produit un **dossier** (démarrage plus rapide, à distribuer en `.zip`). |
| `--windowed` (ou `-w`) | Pas de fenêtre noire de console. Idéal pour les applis Tkinter. |
| `--console` | Garde la console (utile pour **voir les erreurs** pendant les tests). |
| `--name` | Nom du `.exe` généré. |
| `--collect-data cv2` | Inclut les fichiers de données d'OpenCV (ex. les modèles de détection de visages). |
| `--icon icone.ico` | Ajoute une icône personnalisée. |
| `--clean` | Vide le cache de PyInstaller avant de compiler. |
| `--noconfirm` | N'invente pas de questions si `dist/` existe déjà. |

---

## 4. Sans installer Python : GitHub Actions

Si tu n'as pas Python sur ta machine (ou pas de PC Windows), GitHub peut fabriquer l'exe dans le cloud.

1. Crée un dépôt GitHub et envoie-y `photo.py`.
2. Ajoute le fichier `.github/workflows/build.yml` :

```yaml
name: Build PhotoEffets.exe

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  build:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install pyinstaller opencv-python pillow numpy
      - run: pyinstaller --noconfirm --clean --onefile --windowed --name PhotoEffets --collect-data cv2 photo.py
      - uses: actions/upload-artifact@v4
        with:
          name: PhotoEffets-exe
          path: dist/PhotoEffets.exe
```

3. Onglet **Actions** → **Build PhotoEffets.exe** → **Run workflow**.
4. Quand c'est terminé, télécharge l'exe dans la section **Artifacts**.

### Bonus : publier automatiquement dans « Releases »

Pour que les gens téléchargent l'exe directement depuis la page du dépôt, ajoute à la fin du job :

```yaml
      - uses: softprops/action-gh-release@v2
        if: startsWith(github.ref, 'refs/tags/')
        with:
          files: dist/PhotoEffets.exe
```

Puis publie une version avec un tag :

```bat
git tag v1.0
git push origin v1.0
```

---

## 5. Tester avant de distribuer

- Teste l'exe sur **un autre PC** (ou une machine virtuelle) **sans Python installé**.
- Si l'exe se ferme tout de suite, recompile avec `--console` au lieu de `--windowed` pour lire le message d'erreur.
- Vérifie les fonctions qui touchent aux fichiers : ouverture d'image, enregistrement, etc.

---

## 6. Problèmes fréquents

### « Failed to execute script » / l'exe se ferme immédiatement
Recompile avec `--console` et lance l'exe depuis un terminal pour voir l'erreur exacte.

### `ModuleNotFoundError` dans l'exe alors que ça marche en Python
Un module n'a pas été détecté automatiquement. Ajoute-le :
```bat
--hidden-import nom_du_module
```

### Un fichier de données est introuvable (images, polices, modèles…)
Ajoute le fichier ou le dossier :
```bat
--add-data "dossier;dossier"
```
(`;` sous Windows, `:` sous Linux/Mac). Dans le code, utilise ensuite ce chemin pour retrouver les ressources :

```python
import sys, os

def chemin_ressource(relatif):
    base = getattr(sys, "_MEIPASS", os.path.abspath("."))
    return os.path.join(base, relatif)
```

### Windows affiche « Windows a protégé votre PC » (SmartScreen)
Normal pour un exe **non signé**. L'utilisateur clique sur **Informations complémentaires → Exécuter quand même**. Seule une signature de code payante supprime cet avertissement.

### L'antivirus signale l'exe comme suspect
Les exe PyInstaller déclenchent parfois de **faux positifs**. Pour limiter le problème :

- distribue-le dans un `.zip` ou via **GitHub Releases** ;
- préfère `--onedir` à `--onefile` (moins suspect) ;
- compile avec une version à jour de PyInstaller ;
- envoie le fichier sur <https://www.virustotal.com> pour vérifier.

### L'exe est lourd (60 à 100 Mo)
Normal : Python et OpenCV sont embarqués. Pour l'alléger, évite d'installer des bibliothèques inutiles dans l'environnement de build : utilise un **environnement virtuel propre** :

```bat
py -m venv env
env\Scripts\activate
pip install pyinstaller opencv-python pillow numpy
pyinstaller --noconfirm --onefile --windowed --name PhotoEffets --collect-data cv2 photo.py
```

### L'exe démarre lentement
C'est le mode `--onefile` : il se décompresse à chaque lancement. Passe en `--onedir` si c'est gênant.

### Image floue sur écran HD
Déjà géré dans `photo.py` grâce à `SetProcessDpiAwareness`.

---

## 7. Ajouter une icône

1. Convertis ton image en `.ico` (par ex. avec <https://icoconvert.com>).
2. Ajoute l'option :
```bat
--icon icone.ico
```

---

## 8. Alternatives à PyInstaller

| Outil | Points forts | Points faibles |
|---|---|---|
| **PyInstaller** | Simple, très répandu, bien documenté | Faux positifs antivirus possibles |
| **Nuitka** | Compile en C : plus rapide, moins de faux positifs | Build plus long, nécessite un compilateur C |
| **cx_Freeze** | Produit un dossier propre | Moins de hooks automatiques |
| **auto-py-to-exe** | Interface graphique par-dessus PyInstaller | Même base que PyInstaller |

---

## 9. Distribuer l'exe

- **Zip** : mets `PhotoEffets.exe` dans un `.zip` pour éviter certains blocages de navigateurs ou d'antivirus.
- **GitHub Releases** : lien de téléchargement propre, versions numérotées.
- **Site ou cloud** : Google Drive, Dropbox, ton propre site.
- Indique clairement : « Windows uniquement » et la taille du fichier.

---

## 10. Mettre à jour l'application

1. Modifie `photo.py`.
2. Relance `build_exe.bat` (ou le workflow GitHub).
3. Redistribue le nouvel exe en changeant le numéro de version (`v1.1`, `v1.2`…).

---

## Récapitulatif express

```bat
py -m pip install pyinstaller opencv-python pillow numpy
py -m PyInstaller --onefile --windowed --name PhotoEffets --collect-data cv2 photo.py
```

➡️ Ton exe : `dist\PhotoEffets.exe`
