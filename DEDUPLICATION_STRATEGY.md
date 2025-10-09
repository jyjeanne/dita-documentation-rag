# Stratégie de Déduplication pour Topics DITA

## Objectifs

1. **Réduire la redondance** dans la base vectorielle
2. **Améliorer la qualité** des réponses RAG
3. **Optimiser le stockage** ChromaDB
4. **Accélérer les recherches** (moins de chunks à comparer)

---

## Stratégie en 3 Étapes

### Étape 1 : Filtrage du Contenu Non-Significatif

**Critères de suppression :**
- ✗ Chunks vides ou presque vides
- ✗ Chunks trop courts (< 50 caractères)
- ✗ Navigation/métadonnées ("Table of Contents", "See Also")
- ✗ Liens internes sans contenu informatif

**Impact attendu :** ~10-20% de réduction

---

### Étape 2 : Suppression des Duplicatas Exacts

**Méthode : Hash SHA256**
- Normalise le texte (minuscules, whitespace)
- Calcule un hash unique par contenu
- Garde uniquement la première occurrence

**Cas d'usage :**
- Topics réutilisés via `conref`
- Sections copiées-collées
- Éléments répétés dans différents contextes

**Impact attendu :** ~5-15% de réduction

---

### Étape 3 : Suppression des Quasi-Duplicatas

**Méthode : Jaccard Similarity**
- Compare les ensembles de mots
- Similarité = |A ∩ B| / |A ∪ B|
- Seuil par défaut : 85%

**Paramètres ajustables :**
```python
# Strict (plus de déduplication)
similarity_threshold=0.80  # 80% similaire = duplicata

# Modéré (recommandé)
similarity_threshold=0.85  # 85% similaire = duplicata

# Conservateur (moins de déduplication)
similarity_threshold=0.90  # 90% similaire = duplicata
```

**Cas d'usage :**
- Variantes linguistiques ("créer un fichier" vs "création d'un fichier")
- Contenu légèrement modifié entre versions
- Paraphrases avec même contenu informatif

**Impact attendu :** ~10-30% de réduction

---

## Utilisation

### Option 1 : Déduplication Seule

```bash
# Dédupliquer les chunks existants
uv run python src/deduplicator.py
```

**Entrée :** `output/processed/processed_chunks.jsonl`
**Sortie :** `output/processed/deduplicated_chunks.jsonl`

### Option 2 : Pipeline Complet avec Déduplication

```bash
# Pipeline complet : déduplication + indexation
uv run python scripts/build_index_with_dedup.py
```

**Étapes automatiques :**
1. Charge les chunks traités
2. Applique les 3 étapes de déduplication
3. Construit l'index ChromaDB avec les chunks dédupliqués

### Option 3 : Mise à Jour de l'Index Builder

Modifier `src/index_builder.py` pour utiliser automatiquement les chunks dédupliqués :

```python
# Dans main()
builder = RAGIndexBuilder(
    chunks_file=Config.OUTPUT_DIR / "processed" / "deduplicated_chunks.jsonl",
    # au lieu de "processed_chunks.jsonl"
    ...
)
```

---

## Réglage Fin du Seuil de Similarité

### Test Comparatif

```python
from src.deduplicator import DITADeduplicator

# Tester différents seuils
for threshold in [0.80, 0.85, 0.90, 0.95]:
    dedup = DITADeduplicator(similarity_threshold=threshold)
    stats = dedup.deduplicate(input_file, output_file)
    print(f"Threshold {threshold}: {stats['kept_chunks']} chunks kept")
```

### Recommandations par Cas d'Usage

| Cas d'Usage | Seuil Recommandé | Raison |
|-------------|------------------|--------|
| **Documentation répétitive** | 0.80 | Beaucoup de duplicatas |
| **Documentation modulaire** | 0.85 | **Recommandé (défaut)** |
| **Documentation unique** | 0.90 | Peu de duplicatas |
| **Contenu technique précis** | 0.95 | Préserver les nuances |

---

## Métriques de Qualité

### Avant Déduplication (Votre Cas Actuel)
```
Total chunks: 174
Duplicates: ?
Index size: 1.5 MB
```

### Après Déduplication (Estimé)
```
Total chunks: ~120-140 (réduction 20-30%)
Duplicates: 0
Index size: ~1.0 MB (réduction 30%)
Query time: Plus rapide
Response quality: Meilleure (moins de bruit)
```

---

## Avantages de la Déduplication

### 1. Qualité des Réponses ✓
- Moins de contexte redondant envoyé au LLM
- Réponses plus diversifiées
- Meilleure couverture des topics

### 2. Performance ✓
- Recherche vectorielle plus rapide
- Moins de tokens consommés par le LLM
- Meilleur temps de réponse global

### 3. Stockage ✓
- Base ChromaDB plus légère
- Moins d'embeddings à stocker
- Réduction des coûts (si API payante)

---

## Limitations

### Faux Positifs Possibles
- Contenu similaire mais contextes différents
- Définitions standard répétées intentionnellement

### Solution
- Ajuster le `similarity_threshold`
- Ajouter des règles métier spécifiques
- Conserver les duplicatas dans certains types de topics

---

## Monitoring

### Vérifier la Qualité après Déduplication

```bash
# 1. Comparer les résultats avant/après
uv run python app.py

# 2. Tester avec des questions types
# - Questions factuelles simples
# - Questions nécessitant plusieurs sources
# - Questions sur des détails précis

# 3. Vérifier que les sources restent diversifiées
```

### Statistiques à Surveiller
- Nombre de chunks conservés vs supprimés
- Distribution par type de topic (concept, task, reference)
- Couverture des fichiers sources (tous représentés ?)

---

## Exemples de Redondances Typiques en DITA

### 1. Conref (Content Reference)
```xml
<!-- Réutilisé 10 fois dans différents topics -->
<p conref="reuse.dita#warning-data-loss"/>
```
**Solution :** Déduplication exacte supprime 9 copies

### 2. Définitions Répétées
```
Topic A: "XML est un langage de balisage..."
Topic B: "Le XML (eXtensible Markup Language) est un langage de balisage..."
```
**Solution :** Quasi-duplicata détecté (similarité > 85%)

### 3. Procédures Similaires
```
Task A: "1. Ouvrir le fichier 2. Modifier 3. Sauvegarder"
Task B: "1. Ouvrez le fichier 2. Éditez 3. Enregistrez"
```
**Solution :** Quasi-duplicata détecté si très similaire

---

## Configuration Avancée

### Personnaliser les Filtres

Modifier `src/deduplicator.py` :

```python
# Ajouter des patterns spécifiques à votre documentation
non_content_patterns = [
    'copyright',
    'version',
    'last updated',
    # Ajoutez vos patterns ici
]

# Ajuster la longueur minimale
min_length = 100  # au lieu de 50
```

### Préserver Certains Duplicatas

```python
# Dans _is_meaningful_content()
# Toujours garder les topics de type "reference"
if chunk['metadata'].get('type') == 'reference':
    return True
```

---

## Commandes Rapides

```bash
# Pipeline complet avec déduplication
uv run python scripts/build_index_with_dedup.py

# Déduplication seule (test)
uv run python src/deduplicator.py

# Reconstruire l'index avec chunks dédupliqués
uv run python src/index_builder.py  # (après modification du chemin)
```

---

## Résultats Attendus pour Votre Dataset

**Dataset actuel :**
- 105 topics DITA
- 174 chunks
- Types : concept, task, reference, learningAssessment

**Estimation après déduplication :**
- ~120-140 chunks conservés
- ~30-50 chunks supprimés (duplicatas)
- Réduction : 20-30%
- Qualité : Améliorée

---

## Prochaines Étapes

1. **Tester la déduplication** :
   ```bash
   uv run python src/deduplicator.py
   ```

2. **Comparer les résultats** avant/après

3. **Ajuster le seuil** si nécessaire (0.80 - 0.95)

4. **Reconstruire l'index** :
   ```bash
   uv run python scripts/build_index_with_dedup.py
   ```

5. **Tester l'application** :
   ```bash
   uv run python app.py
   ```
