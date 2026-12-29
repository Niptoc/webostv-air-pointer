# Air Pointer pour TV LG webOS

[English](README.md) · **Français**

Déplacez la flèche de votre TV LG en bougeant votre téléphone, comme avec la Magic Remote. L'intégration fournit sa carte de tableau de bord : rien d'autre à installer.

- **Viser** : gardez le doigt sur le pavé et bougez le téléphone. Le gyroscope déplace la flèche, et la gravité garde le geste droit même si le téléphone est incliné.
- **Pavé tactile** : glissez le doigt, comme sur un ordinateur portable. Fonctionne sur tout écran tactile.
- **Appui bref** pour cliquer.
- Boutons Retour, Accueil, Menu et lecture, que vous pouvez masquer.
- Les mouvements partent aussitôt et sont répartis en 60 pas par seconde au plus : la flèche glisse même si le Wi-Fi est irrégulier.
- En français et en anglais.

## Prérequis

- Home Assistant 2026.12 ou plus récent.
- La TV configurée avec l'intégration [LG webOS TV](https://www.home-assistant.io/integrations/webostv) fournie avec Home Assistant.
- Pour **Viser** : un téléphone avec gyroscope et Home Assistant ouvert en HTTPS. Les navigateurs bloquent les capteurs de mouvement en HTTP. Le pavé tactile s'en passe.

## Installation

1. [Ouvrez Air Pointer dans la Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Niptoc&repository=webostv-air-pointer&category=integration), ajoutez le dépôt et choisissez **Télécharger**. Vous pouvez aussi ajouter `https://github.com/Niptoc/webostv-air-pointer` comme **Intégration** dans **Paramètres → Marketplace → ⋮ → Dépôts personnalisés**.
2. Redémarrez Home Assistant.
3. Dans **Paramètres → Appareils et services → Ajouter une intégration**, choisissez **Air Pointer for LG webOS TV**. Allumez la TV, saisissez son adresse IP, puis acceptez la demande affichée sur la TV.
4. Modifiez un tableau de bord, choisissez **Ajouter une carte**, sélectionnez votre TV, puis la carte **Air Pointer** suggérée.

Si la carte n'apparaît pas dans l'application mobile, fermez puis rouvrez l'application.

## Mise à jour depuis la version 0.1

La version 0.1 empruntait la connexion de l'intégration LG webOS TV. Après la mise à jour, Home Assistant vous demande d'associer Air Pointer à la TV une seule fois : ouvrez la notification ou **Paramètres → Appareils et services**. Vos cartes ne changent pas.

## Options de la carte

```yaml
type: custom:webostv-air-pointer-card
entity: media_player.tv_salon
name: Salon         # titre facultatif
mode: aim           # ou touch
speed: 1            # de 0.3 à 3
navigation: true    # boutons Retour, Accueil et Menu
playback: true      # boutons Retour rapide, Lecture, Pause et Avance rapide
```

Toutes les options sont dans l'éditeur visuel. `mode` et `speed` sont des valeurs de départ : chaque appareil retient ensuite son choix.

## Bon à savoir

- La flèche fonctionne dans les menus de la TV et les applications compatibles avec la Magic Remote. Elle ne commande pas les appareils branchés en HDMI.
- Air Pointer a sa propre association et sa propre connexion avec la TV. Il se connecte quand une carte est affichée et se déconnecte après cinq minutes sans geste. L'intégration LG webOS TV fournit l'entité de la TV et les boutons.
- Attribuez une adresse IP fixe à la TV dans votre box. Si l'adresse change, choisissez **Reconfigurer** sur l'entrée Air Pointer.
- Pour plusieurs TV, ajoutez l'intégration une fois pour chacune.
- Il faut avoir le droit de commander l'entité de la TV.
- Développé avec une LG OLED55C1 et des téléphones Android. Les retours sur d'autres modèles sont les bienvenus dans les [tickets](https://github.com/Niptoc/webostv-air-pointer/issues).

Projet indépendant, sans lien avec LG Electronics ni approbation de sa part. [Licence MIT](LICENSE).
