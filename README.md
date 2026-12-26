# SAAM corp • Contrôle RAM avant expédition

Version de travail pour Odoo Community 20, module technique `saam_ram_control`. Le technicien relève les capacités par emplacement dans le BIOS ou l’UEFI. Le module les compare au nombre de barrettes de chaque capacité prévu par les nomenclatures. Un responsable distinct autorise le bon PDF. Le magasinier vérifie ce bon avant expédition.

**Point de départ sous Windows** — Ouvrir [le guide](docs/Guide_RAM_SAAM.pdf) à la page 1. [La fiche de cadrage](docs/Cadrage_SAAM_RAM.pdf) contient le processus et la comparaison documentaire. [La conception](docs/Conception.md) détaille les données, les cas à tester et la démonstration.

## V4 pour Odoo 20

La V4 conserve les identifiants XML du module installé, les modèles métier, les données et les groupes de la V3. Elle réorganise les indicateurs et les champs de saisie, distingue les essais précédents et ajoute des filtres. Le rapport dispose de son propre format A4. Les valeurs proviennent de la fiche validée. L’impression d’une simulation reste signalée.

### Si la V3 est déjà installée

1. Utiliser le lanceur de la V4 en dehors de SAAM_Demarrage et suivre la page 1 du guide. Le test sur base vide est distinct d’un test de migration.
2. Après réussite, créer une sauvegarde ZIP récente de SAAM_corp avec le filestore. Garder la V3 hors du dossier addons comme copie de secours. Ne jamais désinstaller le module pour effectuer la mise à niveau.
3. Fermer les formulaires puis lancer Arreter.cmd. Déplacer l’ancien dossier saam_ram_control vers un dossier de secours hors de addons. Copier le nouveau dossier saam_ram_control dans addons. Garder saam_donnees intact. Démarrer avec Demarrer.cmd.
4. Dans Apps en mode développeur, mettre à jour la liste des Apps, supprimer les filtres et rechercher le module saam_ram_control. Dans le menu de sa fiche, utiliser la commande de mise à niveau du module installé. Contrôler la version 20.0.1.1.0. Actualiser avec Ctrl + F5.
5. Ouvrir PC-DEMO-001 et réimprimer le bon validé avec le bouton Bon PDF. Comparer le résultat à la première sortie. Contrôler ensuite PC-DEMO-002 et PC-SAAM-002 sans changer leurs états. Vérifier les filtres et les colonnes du kanban. En cas de problème, conserver le détail de l’erreur. Une simple remise des anciens fichiers ne rétablit pas les vues déjà chargées en base.

### Contenu de la livraison

Extraire **SAAM_RAM_Odoo20_v4.zip** dans un dossier vide. Ouvrir le dossier **Projet_RAM_v4**. La version technique est 20.0.1.1.0. L’ancien répertoire de test peut rester en place. Ne fusionner aucun dossier. Le lanceur indique « SAAM RAM v4 » et affiche un diagnostic en cas d’échec. Conserver le journal complet sur son PC.

Le bouton **Bon PDF** demande directement le rapport avec `config=False` après le contrôle de l’autorisation et du visa. Ce choix reste local au bouton et laisse la configuration générale de la société intacte. Le test vérifie le type d’action, le modèle QWeb, le format PDF et l’identité de la fiche demandée. Il faut encore ouvrir le PDF dans le navigateur et vérifier le contenu du document après validation.

Le cahier des charges cite le nom historique ir.model.access.csv. Dans Odoo 20, le fichier correspondant est **security/ir.access.csv**. Ses dix permissions sont complétées par trois restrictions communes aux sociétés actives. security/groups.xml déclare les groupes. Références pour le rapport • [droits Odoo 20](https://www.odoo.com/documentation/20.0/fr/developer/tutorials/server_framework_101/04_securityintro.html) et [règles par société](https://www.odoo.com/documentation/20.0/developer/tutorials/restrict_data_access.html).

## 1. Vérifier sur une base vierge

Prérequis pour le lanceur fourni • Windows, PowerShell, Docker Desktop démarré avec moteur Linux local, Docker Compose, accès aux images odoo:20.0 et postgres:16. Le script vérifie le contexte local Windows par canal nommé. Il ne nécessite aucun identifiant de SAAM_corp.

1. Extraire le ZIP dans un nouveau dossier de Documents. Garder ensemble les éléments de Projet_RAM_v4. Conserver séparément la sauvegarde ZIP de SAAM_corp.
2. Lancer **Tester_RAM.cmd**. Le script crée un projet Compose temporaire avec un nom aléatoire, une base PostgreSQL en mémoire, un mot de passe éphémère et le module en lecture seule. Aucun port n’est publié. Le script attend la fin d’Odoo puis retire les conteneurs et volumes du seul projet de test. Laisser la fenêtre ouverte.
3. Lire le bilan. Le message **TEST RAM REUSSI** exige une sortie correcte du processus, la présence de TestSaamRam et un bilan reconnu avec au moins sept tests, dont les deux cas ajoutés en V4, sans échec ni erreur. Si le format du journal diffère, vérifier manuellement le bilan dans test_ram.log. Si le test échoue, relever la première erreur ou le dernier Traceback et conserver le journal localement. Ne pas poursuivre l’installation avant résolution.
4. Conserver une capture du bilan pour le rapport. La base temporaire disparaît après le test. Il est normal qu’aucune page du navigateur ne s’ouvre.

Sans Docker, les calculs et déclarations se vérifient séparément depuis Projet_RAM_v4 avec Python 3.10 ou supérieur.

```shell
python -B -m unittest discover -s tests -v
```

Les 18 tests externes couvrent le moteur, le CSV du TP5, les fichiers déclarés, les boutons, les droits Odoo 20 et les restrictions par société ainsi que le modèle du bon PDF et la syntaxe Python. Les 7 tests Odoo couvrent l’écart, la correction et l’approbation, le retour en atelier, la référence manquante, la nomenclature multiniveau, les écarts successifs et le rendu HTML du bon. Il reste à vérifier les vraies permissions des trois rôles, le rendu PDF, les vues et le lien avec un ordre terminé dans l’interface.

## 2. Installer sur l’environnement de projet

Après un test réussi et une sauvegarde à jour, fermer les formulaires et lancer Arreter.cmd dans SAAM_Demarrage. Copier uniquement le dossier saam_ram_control dans le dossier addons monté par le service Odoo. Conserver le dossier saam_donnees et tous les fichiers existants.

Le manifeste doit se trouver à cet emplacement sous Windows.

```text
Documents\SAAM_Demarrage\addons\saam_ram_control\__manifest__.py
```

Relancer Demarrer.cmd. Sur [la page Apps locale](http://127.0.0.1:8071/odoo/apps?debug=1), vérifier la base SAAM_corp puis utiliser **Mettre à jour la liste des Apps**. Retirer le filtre Apps, rechercher le nom technique `saam_ram_control` et activer **SAAM - Contrôle RAM**. Les dépendances sont base, web et mrp (Fabrication). Pour une autre instance locale, copier le module dans son chemin addons, redémarrer le service puis actualiser la liste des applications.

Le module reste indépendant de saam_donnees. À la première installation, si les identifiants du catalogue SAAM sont présents, le module ajoute ses propres correspondances. Sous **Contrôle RAM → Articles RAM**, vérifier le tableau suivant et créer les correspondances absentes avec les produits existants.

| Articles | Rôle | Go par barrette |
|---|---|---|
| PF1 et PF2 | PC fini | 0 |
| S1 | Sous-assemblage | 0 |
| A5 | Barrette RAM | 8 |
| A1 à A4 | Autre composant | 0 |

Le classement s’applique au modèle d’article. Pour un article partagé, la correspondance est commune aux sociétés qui ont accès à cet article. La prévision est figée à la création de chaque fiche.

## 3. Rôles et premier exercice

Dans **Paramètres → Utilisateurs et Sociétés → Utilisateurs**, affecter les rôles du module à des utilisateurs internes de la même société. Vérifier aussi la lecture des articles et ordres dans Fabrication pour les personnes concernées. Aucune invitation par e-mail n’est nécessaire pour un test avec des comptes locaux existants.

- **Technicien RAM** crée ses fiches et gère ses propres tentatives.
- **Responsable RAM** gère le classement, examine les dossiers et valide ou demande une reprise.
- **Magasinier RAM** consulte les fiches et peut imprimer un bon approuvé.
- L’administrateur des paramètres a accès aux actions du module. Il doit également respecter la séparation entre auteur et valideur.

Comme technicien, ouvrir **Contrôle RAM → Contrôles → Nouveau**, saisir PC-DEMO-001, choisir **Exercice PF2**, puis enregistrer avant de saisir les mesures. Ajouter DIMM1 avec 16 et DIMM2 avec 0. Cocher le relevé complet, cliquer sur **Comparer**, puis **Nouvel essai**. Ajouter deux nouvelles lignes de 8 Go. Cocher le relevé complet, comparer et se connecter avec un compte responsable différent pour valider. Ouvrir **Bon PDF** et vérifier la mention SIMULATION. Les exercices PF1 et PF2 sont intégrés et disponibles même sans catalogue.

Pour vérifier le lien avec le TP5, sélectionner **Ordre de fabrication**, vérifier que l’ordre choisi correspond au PF2 terminé pour une unité et contrôler la prévision de 2 × 8 Go. Utiliser une référence unique et une base de démonstration pour les essais. Une fiche liée à un ordre est durable et unique par ordre. Une mesure fictive doit rester en mode Exercice. Éviter toute validation réelle en l’absence de relevé matériel.

## 4. Versionner et préparer la remise

L’archive distribuée contient SAAM_RAM.bundle, une copie du dépôt Git local au moment de la livraison. Depuis le dossier extrait Projet_RAM_v4, restaurer l’historique dans un nouveau dossier avec Git installé.

```shell
git clone SAAM_RAM.bundle ../SAAM_RAM_git
git -C ../SAAM_RAM_git log --oneline
```

Poursuivre les modifications dans le clone. Garder les sauvegardes, mots de passe, journaux et données privées hors du dépôt. Le dépôt distant et le lien à communiquer à l’enseignant restent à créer avec le groupe. Le module est une version de travail. Reporter uniquement les résultats observés et les captures réelles dans le rapport.
