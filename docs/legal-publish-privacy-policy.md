# Politique de Confidentialité — ToomToon

*Version prête à publier telle quelle sur toomcomics.com (page "Politique de Confidentialité" ou "Vie privée"). Ne contient aucune annotation interne — pour le document de travail annoté, voir `docs/legal.md`.*

**Dernière mise à jour : 22 décembre 2026**

## Article 1 — Responsable de traitement

Le responsable du traitement des données à caractère personnel collectées via l'application ToomToon et ses services associés est :

TOOM, SARL, 4 bis rue André Dessaux, 45400 Fleury-les-Aubrais, France — SIREN 843 410 382.

Pour toute question relative à vos données personnelles ou pour exercer vos droits, contactez-nous à : **editiontoom@gmail.com**.

Toom n'a pas désigné de Délégué à la Protection des Données (DPO), cette désignation n'étant pas obligatoire au regard de la nature et du volume des données traitées à ce jour.

## Article 2 — Données collectées

### 2.1 Données de compte
Email, nom d'utilisateur, mot de passe (jamais stocké en clair : il est haché avant tout enregistrement), langue préférée, préférence d'activation des notifications.

### 2.2 Données d'abonnement et de paiement
Historique des abonnements souscrits (formule, dates, statut), identifiant de paiement et de client chez le prestataire de paiement (Stripe), montant et devise de la transaction. **Le numéro de carte bancaire n'est jamais transmis à Toom ni stocké par Toom** : il est saisi directement sur l'interface sécurisée du prestataire de paiement (Stripe, ou Google Play / Apple selon le canal d'achat).

### 2.3 Données d'usage
Historique de lecture (séries et épisodes consultés, dernière page lue), commentaires publiés et « likes » donnés, notifications internes à l'application.

### 2.4 Données techniques
Adresse IP (utilisée notamment pour la protection contre les tentatives de connexion abusives), journaux techniques de connexion au serveur, conservés 90 jours (voir Article 4).

### 2.5 Images et contenus téléversés
Les visuels des webtoons, épisodes et articles sont hébergés par le prestataire Cloudinary (voir Article 6). Ces contenus sont gérés par l'équipe éditoriale de Toom et ne constituent pas des données personnelles des utilisateurs lecteurs.

### 2.6 Ce que nous ne collectons pas
Nous ne collectons pas de données de localisation précise, de données biométriques, ni de moyens de paiement en clair. L'application ne contient pas d'outil de suivi publicitaire ou d'analyse comportementale tiers (pas de cookie publicitaire, pas de pixel de suivi) à la date de rédaction.

## Article 3 — Finalités et bases légales du traitement

| Finalité | Données concernées | Base légale (RGPD art. 6) |
|---|---|---|
| Création et gestion du compte utilisateur | Données de compte | Exécution du contrat |
| Fourniture de l'accès au catalogue et aux fonctionnalités (lecture, historique, commentaires) | Données de compte et d'usage | Exécution du contrat |
| Gestion des abonnements et paiements | Données d'abonnement et de paiement | Exécution du contrat ; obligation légale (facturation/comptabilité) pour la conservation des données de facturation |
| Sécurité du Service (limitation des tentatives de connexion, prévention de la fraude) | Adresse IP, journaux techniques | Intérêt légitime |
| Modération des commentaires | Contenu des commentaires, identité de l'auteur | Exécution du contrat ; intérêt légitime |
| Traitement des données d'un mineur de moins de 15 ans | Données de compte | Consentement du représentant légal (art. 8 RGPD, art. 45 loi Informatique et Libertés) |

Toom ne réalise à ce jour aucune prospection commerciale par email ni traitement à finalité publicitaire.

La fourniture des données de compte (email, mot de passe) est nécessaire à la création d'un compte et à l'exécution du contrat avec Toom ; à défaut, la création de compte et l'accès aux fonctionnalités associées ne sont pas possibles. La consultation d'une partie du catalogue reste toutefois possible sans création de compte (voir Article 2 des Conditions Générales d'Utilisation).

Toom ne procède à aucune décision individuelle automatisée ni à aucun profilage produisant des effets juridiques à votre égard ou vous affectant de manière significative, au sens de l'article 22 du RGPD.

## Article 4 — Durées de conservation

- **Compte utilisateur et données d'usage associées** : conservées pendant toute la durée d'utilisation du Service, jusqu'à suppression du compte par l'utilisateur ou par Toom. La suppression du compte entraîne la suppression immédiate de l'historique de lecture, des abonnements et des notifications liés à ce compte.
- **Commentaires publiés** : après suppression du compte, les commentaires déjà publiés peuvent rester visibles mais sont automatiquement dissociés de l'identité de leur auteur (le nom d'utilisateur n'est plus affiché).
- **Données de facturation et de paiement** : conservées 10 ans à compter de la clôture de l'exercice comptable concerné, conformément à l'obligation légale de conservation des documents comptables (article L123-22 du Code de commerce), même après suppression du compte applicatif.
- **Code de réinitialisation de mot de passe** : conservé 15 minutes puis supprimé automatiquement.
- **Jeton de connexion (session)** : le jeton d'accès est valable 30 minutes ; le jeton de renouvellement (« refresh token ») est valable 30 jours pour un compte utilisateur, ou 12 heures pour un compte administrateur, ou jusqu'à déconnexion/révocation explicite.
- **Journaux techniques serveur** : conservés 90 jours puis purgés.

## Article 5 — Destinataires des données

Vos données sont accessibles :
- à l'équipe de Toom habilitée (gestion éditoriale et support) ;
- aux sous-traitants techniques listés à l'Article 6, dans la stricte mesure nécessaire à l'exécution de leur prestation.

Vos données ne sont jamais vendues à des tiers.

## Article 6 — Sous-traitants et prestataires

| Prestataire | Rôle | Données concernées | Localisation / garanties |
|---|---|---|---|
| Stripe | Traitement des paiements par carte bancaire | Données de paiement et de facturation | Stripe est certifié PCI-DSS. Un éventuel transfert hors Union européenne (notamment vers les États-Unis) est encadré par les clauses contractuelles types de la Commission européenne. |
| Cloudinary | Hébergement et diffusion des images (couvertures, pages d'épisodes) | Fichiers images (pas de données personnelles de lecteurs) | Société américaine ; un éventuel transfert hors Union européenne est encadré par les clauses contractuelles types de la Commission européenne. |
| Google Play (Google LLC) | Traitement des paiements d'abonnement sur Android | Données de paiement (gérées par Google) | Non applicable à ce jour — fonctionnalité prévue, non encore intégrée. |
| Render | Hébergement du backend applicatif | Toutes les données transitant par l'API | Région Francfort (Allemagne), Union européenne. |
| MongoDB Atlas | Hébergement de la base de données | Toutes les données de l'application (comptes, abonnements, historique, commentaires) | Région Paris (France), Union européenne. |
| IONOS | Hébergement du site toomcomics.com | Selon configuration du site | Voir Article 10 ci-dessous concernant les cookies du site. |

Lorsqu'un sous-traitant est situé hors de l'Union européenne, Toom veille à ce que le transfert soit encadré par des garanties appropriées (clauses contractuelles types de la Commission européenne ou équivalent).

## Article 7 — Sécurité des données

Toom met en œuvre des mesures techniques de sécurité, notamment : hachage des mots de passe (bcrypt), jetons d'authentification à durée de vie limitée et révocables (avec une durée réduite pour les comptes administrateurs), limitation du nombre de tentatives de connexion, chiffrement de l'ensemble des échanges (HTTPS), stockage de la session d'administration dans un cookie inaccessible aux scripts (HttpOnly), et accès restreint aux fonctions d'administration.

En cas de violation de données à caractère personnel présentant un risque pour vos droits et libertés, Toom s'engage à notifier la Commission Nationale de l'Informatique et des Libertés (CNIL) dans un délai de 72 heures après en avoir eu connaissance, conformément à l'article 33 du RGPD, et à vous en informer directement lorsque cette violation présente un risque élevé pour vos droits et libertés, conformément à l'article 34 du RGPD.

## Article 8 — Vos droits

Conformément au RGPD, vous disposez des droits suivants sur vos données personnelles :
- **Droit d'accès** : obtenir une copie des données que nous détenons sur vous ;
- **Droit de rectification** : corriger des données inexactes (modifiable directement dans les réglages du compte pour le nom d'utilisateur, l'email et la langue) ;
- **Droit à l'effacement** : demander la suppression de votre compte et des données associées (réalisable directement depuis les réglages de l'application, bouton « Supprimer mon compte ») ;
- **Droit à la limitation du traitement** ;
- **Droit d'opposition**, pour les traitements fondés sur l'intérêt légitime ;
- **Droit à la portabilité** : recevoir vos données dans un format structuré et couramment utilisé ;
- **Droit de retrait du consentement**, lorsque le traitement repose sur le consentement (notamment pour un compte créé avec l'accord d'un représentant légal) ;
- **Droit d'introduire une réclamation** auprès de la Commission Nationale de l'Informatique et des Libertés (CNIL) — www.cnil.fr.

**Comment exercer vos droits :**
- La suppression du compte et certaines corrections de profil sont disponibles directement dans l'application (réglages du compte).
- Pour toute autre demande (accès, portabilité, limitation, opposition, ou toute question), écrivez à **editiontoom@gmail.com** en précisant votre demande et l'adresse email associée à votre compte. Nous répondons dans un délai maximum d'un mois, conformément au RGPD. Une pièce justificative d'identité peut être demandée en cas de doute raisonnable sur votre identité.

## Article 9 — Mineurs

Le Service, notamment la collection jeunesse, peut être utilisé par des mineurs. La création d'un compte par un mineur de moins de 15 ans nécessite le consentement de son représentant légal (article 8 RGPD, article 45 de la loi Informatique et Libertés). Les représentants légaux peuvent exercer les droits décrits à l'Article 8 pour le compte du mineur dont ils ont la charge, en écrivant à editiontoom@gmail.com.

## Article 10 — Cookies et technologies similaires

L'application mobile n'utilise pas de cookies publicitaires ou de suivi tiers ; elle utilise uniquement un stockage technique local sur l'appareil pour conserver votre session de connexion, indispensable au fonctionnement du Service. Le panel d'administration utilise un cookie strictement technique et nécessaire (session administrateur), inaccessible aux scripts et non utilisé à des fins de suivi.

Le site toomcomics.com peut utiliser des cookies strictement nécessaires à son fonctionnement (par exemple la session technique de son outil de gestion de contenu).

## Article 11 — Modification de la politique de confidentialité

Toom peut modifier la présente politique pour refléter une évolution du Service ou de la réglementation. Toute modification substantielle sera portée à la connaissance des utilisateurs via l'application.
