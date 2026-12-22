# Fonctionnalités manquantes avant mise en prod

Ce fichier liste ce qu'il reste à faire pour que ToomToon soit prêt à l'utilisation. Il est mis à jour à chaque session de travail : un point terminé est **retiré** de la liste, pas juste cochée — ce fichier ne doit contenir que ce qui reste à faire.

Dernière mise à jour : 2026-12-22

---

## 🔴 Bloquant — rien ne marche en prod sans ça

- [ ] **Incohérence de prix entre les deux grilles tarifaires** (flux de paiement historique vs flux Stripe Checkout réel) **et médiateur de la consommation non désigné** — bloquent la publication des CGV (obligatoire avant toute vente à des consommateurs en France) ; CGU et Politique de Confidentialité sont prêtes à publier (`docs/legal-publish-cgu.md`, `docs/legal-publish-privacy-policy.md`), les CGV attendent ces deux décisions. **Marqué priorité explicite par l'utilisateur le 2026-12-22 — à reprendre bientôt.**
- [ ] **Clés Stripe réelles** : `STRIPE_SECRET_KEY` / `STRIPE_PUBLISHABLE_KEY` / `STRIPE_WEBHOOK_SECRET` vides dans `backend/.env`.
- [ ] **SMTP configuré** : l'infrastructure d'envoi d'email existe (`backend/email_service.py`) mais `SMTP_HOST`/`SMTP_USER`/`SMTP_PASSWORD`/`SMTP_FROM_EMAIL` sont vides → aucun email n'est réellement envoyé (ni confirmation d'abonnement, ni réinitialisation de mot de passe, qui reste seulement loggée côté serveur).
- [ ] **Clé Android RevenueCat réelle** (`goog_...`) à la place de la clé Test Store, une fois Google Play Console validé.
- [ ] **Produits créés dans Google Play Console** (`plan_1_month`, `plan_3_months`, `plan_12_months`) + RevenueCat lié au compte de service Google.
- [ ] **Build EAS `production`** : le profil `preview` a été buildé et testé avec succès sur device réel (APK installée, fonctionnelle) ; il reste à faire le build `production` (AAB) pour la soumission effective au Play Store, une fois le compte développeur Google Play Console créé.
- [ ] **Publier CGU + Politique de Confidentialité sur toomcomics.com** : contenu prêt (voir ci-dessus), reste à créer les pages WordPress elles-mêmes. Utiliser les slugs `/cgu` et `/confidentialite` (ou `/politique-de-confidentialite`) pour matcher les URLs déjà codées dans `frontend/src/constants/legal.ts` — sinon il faudra aussi mettre à jour ce fichier avec les vraies URLs choisies. Requis par Google Play Console (URL de politique de confidentialité publique obligatoire).

## 🟠 Sécurité / légal identifiés mais pas encore traités

- [ ] Suppression de compte accessible uniquement depuis l'app — Google Play exige aussi une option **web**, indépendante de l'app.
- [ ] Aucune vérification d'âge ni consentement parental pour les mineurs (la collection jeunesse est accessible sans contrôle).
- [ ] `delete_account` ne peut pas annuler un abonnement Google Play (Google est le marchand) — un avertissement est loggé pour le support, mais rien d'automatique.

## 🟡 Qualité / dette technique

- [ ] Ancien flux de paiement `PaymentIntent` (`create-intent`/`confirm`/`test-confirm`) : confirmé inutilisé par l'app réelle (elle passe par Stripe Checkout), à supprimer.
- [ ] Pas de monitoring d'erreurs (Sentry ou équivalent) ni de logs structurés — juste du texte brut aujourd'hui.
- [ ] Pas de sauvegardes de base de données prévues.
- [ ] Pas de journal des actions admin (audit log).
- [ ] Déploiement automatisé : le `Dockerfile`/`render.yaml` permettent un déploiement manuel ou via le dashboard Render, mais la CI (`.github/workflows/ci.yml`) ne déploie toujours rien automatiquement au push sur `main`.

## 🟢 Fonctionnalités reportées délibérément (pas des oublis)

- [ ] Connexion via compte Google (reportée le 2026-10-30).
- [ ] Téléchargement hors-ligne (reporté — actuellement juste un bouton "Fonctionnalité à venir" dans les réglages, aucun code derrière).

---

## Déjà fait (pour mémoire, retiré de la liste au fur et à mesure)

Authentification sécurisée (bcrypt, JWT court + refresh token révocable, rate limiting), webhooks Stripe et RevenueCat vérifiés et testés, stockage image Cloudinary, suppression de compte qui annule aussi Stripe, consentement CGV explicite à l'achat, formulaire d'inscription validé (email, robustesse du mot de passe, confirmation), 141 tests automatisés côté backend + suite vitest côté panel admin.

Hébergement backend opérationnel : cluster MongoDB Atlas `toomtoon-prod` (région Paris, UE) et service Render (région Francfort, UE) déployés via `Dockerfile`/`render.yaml` (voir `docs/deployment-backend.md`), `/api/health` vérifie réellement la connexion Mongo. Base repartie propre (pas de migration des données de test locales) ; le compte admin se crée au premier login sur `/api/admin`.

Sécurité du panel admin : authentification par cookies `HttpOnly`/`Secure`/`SameSite=Strict` (plus de token en `localStorage`), refresh token admin limité à 12h (vs 30 jours pour les utilisateurs mobiles), bouton de déconnexion, timeout d'inactivité de 3h, message d'erreur générique en cas d'identifiants incorrects, audit complet confirmant que les 30 endpoints admin exigent bien un token valide. App mobile non impactée (toujours Bearer token).

Dette technique : 28 vulnérabilités npm du panel admin corrigées (0 restante), 19 erreurs de lint corrigées (0 restante).

Build EAS `preview` (Android) réalisé et testé avec succès sur device physique réel.

Textes légaux : CGU et Politique de Confidentialité finalisés et prêts à publier tels quels (`docs/legal-publish-cgu.md`, `docs/legal-publish-privacy-policy.md`) ; reste seulement la publication effective sur toomcomics.com (geste WordPress, pas de rédaction à refaire). CGV toujours bloquées, voir 🔴 ci-dessus.
