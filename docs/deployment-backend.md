# Déploiement du backend (Render + MongoDB Atlas)

Ce document décrit comment déployer le backend ToomToon en production. Le code est déjà prêt pour ça (`Dockerfile` + `render.yaml` à la racine du dépôt) ; il reste des étapes côté comptes externes (Atlas, Render) que seul le porteur du projet peut effectuer.

## Ce qui a été préparé dans le dépôt

- **`Dockerfile`** (racine) : build en deux étapes — compile le panel admin (Node/Vite) puis lance le backend FastAPI (Python) qui sert ce panel admin compilé sous `/api/admin`. Cela règle au passage le point « pas de Docker » de `fonctionnalites-manquantes.md`.
- **`render.yaml`** (racine) : blueprint Render qui déclare le service web, le build Docker, le health check (`/api/health`) et la liste des variables d'environnement à renseigner. Les variables marquées `sync: false` ne sont **pas** stockées dans le dépôt — Render te les demandera dans son interface au moment de la création du service.
- **Frontend et admin panel** : aucun changement de code nécessaire. Le frontend lit déjà l'URL du backend via `EXPO_PUBLIC_BACKEND_URL` (`frontend/.env`, non versionné), et le panel admin appelle `/api` en relatif puisqu'il est servi par le même backend.

## Étapes à faire toi-même

### 1. Créer la base de données (MongoDB Atlas)

1. Crée un compte sur [mongodb.com/cloud/atlas](https://www.mongodb.com/cloud/atlas) si pas déjà fait.
2. Crée un cluster gratuit (M0), région **Europe** de préférence (Francfort/Ireland) pour limiter les transferts hors UE (cf. `docs/legal.md`).
3. Dans *Database Access*, crée un utilisateur de base de données avec un mot de passe fort (différent du mot de passe Atlas lui-même).
4. Dans *Network Access*, autorise l'accès depuis `0.0.0.0/0` (Render n'a pas d'IP sortante fixe, y compris sur le plan gratuit). C'est sûr tant que l'utilisateur et le mot de passe de l'étape 3 sont forts — Atlas exige l'authentification dans tous les cas.
5. Récupère la chaîne de connexion (*Connect* → *Drivers* → Python) : elle ressemble à `mongodb+srv://<user>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority`. C'est la valeur de `MONGO_URL`.

### 2. Créer le service sur Render

1. Crée un compte sur [render.com](https://render.com) et connecte ton compte GitHub (le dépôt doit être poussé sur GitHub pour que Render le détecte).
2. *New* → *Blueprint*, sélectionne ce dépôt. Render détecte automatiquement `render.yaml`.
3. Render va lister toutes les variables marquées `sync: false` et te demander de les remplir :
   - `MONGO_URL` : la chaîne récupérée à l'étape 1.
   - `ADMIN_EMAIL` / `ADMIN_PASSWORD` : les identifiants du compte super-admin du panel (choisis un mot de passe fort, différent de celui utilisé en dev).
   - `STRIPE_PUBLISHABLE_KEY` / `STRIPE_SECRET_KEY` / `STRIPE_WEBHOOK_SECRET` : clés **live** depuis le dashboard Stripe (pas les clés test actuellement vides dans `backend/.env`).
   - `CLOUDINARY_CLOUD_NAME` / `CLOUDINARY_API_KEY` / `CLOUDINARY_API_SECRET` : les mêmes valeurs que ton `backend/.env` actuel si tu veux garder le même compte Cloudinary, ou un nouveau compte dédié prod.
   - `REVENUECAT_WEBHOOK_SECRET` : depuis le dashboard RevenueCat (peut être fait plus tard si RevenueCat n'est pas encore branché).
   - `SMTP_HOST` / `SMTP_USER` / `SMTP_PASSWORD` / `SMTP_FROM_EMAIL` : coordonnées de ton prestataire d'envoi d'email transactionnel. Tant que c'est vide, le reset de mot de passe continue à juste être loggé côté serveur (pas d'email réel envoyé) — voir le blocant correspondant dans `fonctionnalites-manquantes.md`.
   - `ALLOWED_ORIGINS` : laisse vide pour l'instant si aucun site web n'appelle l'API depuis un navigateur (le panel admin et l'app mobile ne sont pas concernés par CORS). Sinon, liste les domaines séparés par des virgules, ex. `https://admin.toomcomics.com,https://toomcomics.com`.
   - `JWT_SECRET` et `DB_NAME` sont déjà pré-remplies (générée automatiquement / valeur par défaut).
4. Lance le déploiement. Render construit l'image Docker puis démarre le service.
5. Vérifie que ça fonctionne : `https://<ton-service>.onrender.com/api/health` doit répondre `{"status": "healthy", ...}`.
6. Vérifie le panel admin : `https://<ton-service>.onrender.com/api/admin` doit afficher la page de connexion.

### 3. Repointer l'app mobile vers le backend de prod

Une fois l'URL Render connue :

- Pour les builds EAS `preview`/`production`, il faut que `EXPO_PUBLIC_BACKEND_URL` vaille cette URL au moment du build (actuellement cette variable vient du fichier `frontend/.env`, non lu automatiquement par EAS Build). Deux options :
  - Ajouter un bloc `env` par profil dans `frontend/eas.json` (simple mais la valeur est alors visible dans le dépôt — acceptable ici car ce n'est pas un secret) ; ou
  - Utiliser `eas env:create` pour stocker la variable côté EAS (recommandé si on veut éviter de la committer).
- C'est une étape séparée du blocant « build EAS preview/production » déjà identifié — à faire au moment de ce build, pas forcément maintenant.

## Séparation dev / prod

Le `.env` local et Render pointent vers le **même** cluster Atlas (pas besoin d'un second cluster pour l'instant), mais sont isolés l'un de l'autre :

- **`DB_NAME`** : `toomtoon_dev` en local, `toomtoon_db` sur Render (fixé dans `render.yaml`). Deux bases distinctes dans le même cluster, aucune collision possible.
- **`CLOUDINARY_FOLDER_PREFIX`** : `toomtoon-dev` en local (ajouté à `backend/.env`, non versionné), absent sur Render → la prod garde le dossier par défaut `toomtoon/` (voir `backend/image_storage.py` et `backend/config.py:CLOUDINARY_BASE_FOLDER`). Même compte Cloudinary, dossiers séparés.

Si un jour le volume ou le risque justifie plus d'isolation, on pourra passer à un cluster Atlas et/ou un compte Cloudinary séparés sans changer le code — il suffit de pointer `MONGO_URL`/`CLOUDINARY_*` ailleurs.

## Ce qui reste un choix business (pas technique)

- Le plan Render payant ou gratuit (le plan gratuit met le service en veille après inactivité, ce qui ajoute une latence au premier appel — à éviter pour une app en prod avec de vrais utilisateurs).
- La région Render à choisir (idéalement proche de la région Atlas choisie à l'étape 1, et idéalement en UE pour les mêmes raisons RGPD).
