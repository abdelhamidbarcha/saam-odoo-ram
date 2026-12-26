# Résultats de la V4 du 26 décembre 2026

La révision 47d0ac6 identifie le code vérifié. Les révisions documentaires ultérieures conservent le même module. Les références ci-dessous appartiennent à la base de cours SAAM_corp. Une nouvelle base ne contient pas cet historique.

## Recherche de solutions comparables

Le projet rapproche la composition mémoire des sous-assemblages avec le nombre de barrettes de chaque capacité reconnues au démarrage. L'approbation doit venir d'un second utilisateur. La comparaison a porté sur les descriptions publiques suivantes.

- [Nomenclatures multiniveaux](https://www.odoo.com/documentation/19.0/applications/inventory_and_mrp/manufacturing/advanced_configuration/sub_assemblies.html) et [contrôle de mesure](https://www.odoo.com/documentation/19.0/applications/inventory_and_mrp/quality/quality_check_types/measure_check.html) documentent les sous-ensembles et la mesure avec tolérance.
- [Build Your PC](https://apps.odoo.com/apps/modules/16.0/7d_pc_builder) porte sur la compatibilité des composants à la configuration.
- [MO vs BoM Variance](https://apps.odoo.com/apps/modules/15.0/ivis_mo_bom_variance) rapproche quantités consommées et prévues.
- [Certificate of Analysis](https://apps.odoo.com/apps/modules/19.0/certificate_of_analysis_quality_release) décrit des spécifications par lot, des tests et un certificat.

Aucune de ces descriptions ne présente l'ensemble du contrôle RAM étudié. La recherche ne prétend pas couvrir tous les modules ou leurs personnalisations.

## Vérifications observées

| Cas | Déroulement | Résultat |
|---|---|---|
| PC-DEMO-001 | 16 + 0 Go puis 8 + 8 Go | Reprise malgré un écart nul, puis validation distincte. Le magasinier a téléchargé le bon nº 1 avec le seul essai 2. |
| PC-DEMO-002 | 8 + 0 puis 8 + 16 Go | Écarts de −8 et +8 Go. Le magasinier voit les deux essais sans commande de reprise ni bon. |
| PC-SAAM-002 | Ordre terminé WH/MO/00002 de PF2 | Prévision de deux barrettes de 8 Go. Brouillon visible par le magasinier, sans saisie, comparaison ou bon. Aucun relevé matériel saisi. |
| PC-DEMO-003 | Technicien RAM, exercice PF2, 8 + 8 Go | Essai 1 soumis à un autre compte. Responsable qualité SAAM a validé le 26/12/2026 à 10 h 13 min 47 s. Bon nº 4 avec la mention SIMULATION. |

Le technicien a créé une fiche d'exercice et atteint « À valider » sans commande de validation. Le test de refus de l'auto-approbation a été réalisé séparément avec le compte administrateur. Un relevé vide et un doublon d'emplacement ont également été refusés. Les consignes de saisie restent affichées chez le magasinier sans commande d'édition.

Le journal de la base Docker temporaire affichait 9 tests sans échec ni erreur. Les 18 tests Python hors Odoo forment une suite séparée. Aucun contrôle matériel ni blocage de la livraison n'a été testé. Les références du TP5 restent distinctes des simulations.

## Soutenance de 15 minutes

| Durée | Démonstration |
|---|---|
| 0–2 min | Présenter SAAM et poser la question « 16 Go suffisent-ils à prouver la conformité ? ». |
| 2–5 min | Expliquer la nomenclature PF2, le rôle du S1 et la comparaison avec les solutions existantes. |
| 5–7 min | Montrer les trois modèles et les rôles. Expliquer le test Docker sur base vide. |
| 7–10 min | Présenter les deux essais de PC-DEMO-001 ou créer un exercice PF2 avec une nouvelle référence. Montrer la reprise lorsque le total est correct. |
| 10–13 min | Montrer le visa indépendant de PC-DEMO-003 et le contenu du bon. Comparer les actions du magasinier sur une fiche validée et sur PC-DEMO-002. |
| 13–15 min | Expliquer le brouillon lié au TP5, la saisie manuelle, les limites et les améliorations envisagées. |
