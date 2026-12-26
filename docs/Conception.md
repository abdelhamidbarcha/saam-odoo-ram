# Du contrôle en atelier au module Odoo

## Décision métier

La fiche de cadrage documente le scénario, les acteurs et les solutions voisines étudiées. La contribution proposée associe la nomenclature multiniveau au relevé manuel des barrettes reconnues par le PC. Les descriptions consultées ne suffisent pas à garantir l’absence d’équivalent. La comparaison du 26 décembre 2026 et les résultats sont disponibles dans [Recette.md](Recette.md).

Dans le TP5, un boîtier S1 contient déjà une barrette A5. Le PF1 n’en ajoute aucune. Le PF2 en ajoute une. Le contrôle du PF2 attend donc deux barrettes de 8 Go. Une seule de 16 Go donne un écart nul et déclenche quand même une reprise. Cette règle de composition exacte est un choix métier proposé pour SAAM corp.

## Données

| Modèle | Fonction | Relations et invariants |
|---|---|---|
| saam.ram.part | Classe les produits | Une entrée par product.template. Capacité positive pour la RAM et nulle sinon. |
| saam.ram.control | Fige la prévision, l’état et la décision | Société, technicien et responsable. Un mrp.production terminé pour un PC et son product.product, ou une source d’exercice indépendante. Une fiche par ordre et une référence par société. |
| saam.ram.reading | Enregistre chaque capacité en Go | Plusieurs lignes par contrôle. L’emplacement doit être unique dans une tentative. Zéro signifie vide. |

La fonction profile parcourt les sous-assemblages depuis la nomenclature de l’ordre. À chaque niveau, elle multiplie la quantité requise par la quantité de ligne divisée par la quantité produite par la nomenclature. Une dépendance circulaire, une quantité fractionnaire de barrettes ou une classification absente interrompt le calcul. Les prévisions existantes sont conservées quand une nomenclature change.

La fonction assess compare les nombres de barrettes par capacité, sans tenir compte de leur position. L’écart en Go est le total relevé moins le total prévu. Seules les lignes de la tentative courante participent au calcul. Un relevé partiel reste en brouillon. Le technicien atteste lui-même avoir vérifié les emplacements.

## Cycle de validation

| Départ | Action et responsable | Arrivée |
|---|---|---|
| Brouillon | Le technicien compare un relevé complet qui diffère de la prévision. | À reprendre |
| À reprendre | Le même technicien ouvre un nouvel essai. Les lignes précédentes sont conservées. | Brouillon |
| Brouillon | Le technicien compare un relevé complet conforme. | À valider |
| À valider | Un responsable distinct demande une reprise. | À reprendre |
| À valider | Un responsable distinct valide. Son nom et la date sont enregistrés. | Validé |

## Vérifications manuelles à documenter

| Cas | Résultat attendu | Preuve à conserver |
|---|---|---|
| Base vide | Installation et tests terminés sans erreur | Bilan Docker |
| PF1, 8 Go | À valider | Prévision et relevé |
| PF2, 16 + 0 Go | Écart nul, à reprendre | Fiche avant correction |
| PF2, 8 + 8 Go au second essai | À valider, ancien essai conservé | Fiche après correction |
| PF2, 8 + 0 Go | Écart de −8 Go, à reprendre | Diagnostic |
| Relevé incomplet | Comparaison refusée | Message affiché |
| Deux lignes DIMM1 dans le même essai | Doublon refusé | Message affiché |
| Auteur avec droits de validation | Approbation de son propre dossier refusée | Message affiché |
| Second compte responsable | Validation possible pour un relevé conforme | PDF avec le dernier essai |
| Magasinier | Lecture seule et bon accessible après validation | Capture du menu |
| Ordre de PF2 du TP5 sur copie d’essai | Prévision de 2 × 8 Go issue des deux nomenclatures | Ordre et prévision |

## Périmètre et limites

Les nomenclatures doivent être actives, de type fabrication et exprimées en unités simples, sans lignes conditionnelles par variante. Chaque sous-assemblage doit avoir une seule nomenclature applicable. Les prévisions reflètent les nomenclatures à l’ouverture de la fiche. Les consommations historiques, les lots et les numéros de série ne sont pas rapprochés automatiquement.

Le contrôle ne lit pas le matériel et ne prouve pas la cause d’une anomalie. Les valeurs sont déclaratives. Les tentatives soumises sont préservées mais les modifications intermédiaires du brouillon ne constituent pas un journal complet. Le bon dépend du visa. Aucun mouvement de stock ni blocage de livraison automatique n’est prévu.

## Proposition pour la soutenance de 15 minutes

- 2 minutes pour présenter SAAM corp, le PF2 et le besoin du client.
- 3 minutes pour expliquer le calcul multiniveau, les acteurs et la comparaison avec les solutions voisines.
- 2 minutes pour montrer les modèles, les droits et le test sur base vide.
- 6 minutes pour démontrer les deux tentatives, le changement de compte et le bon PDF.
- 2 minutes pour présenter les limites, les résultats de recette et les pistes d’évolution.
