# Air Pointer for LG webOS TV

**English** · [Français](README.fr.md)

Move the cursor of your LG TV by moving your phone, like the Magic Remote does. The integration comes with its dashboard card: nothing else to install.

- **Aim**: hold the pad and move the phone. The gyroscope moves the cursor, and gravity keeps the gesture straight when the phone is tilted.
- **Touchpad**: slide a finger, like on a laptop. Works on any touch screen.
- **Tap** to click.
- Back, Home, Menu and playback buttons, which you can hide.
- Moves are sent as they happen and paced at up to 60 steps per second, so the cursor glides even on uneven Wi-Fi.
- English and French.

## Requirements

- Home Assistant 2026.12 or later.
- The TV set up with the built-in [LG webOS TV](https://www.home-assistant.io/integrations/webostv) integration.
- For **Aim**: a phone with a gyroscope, and Home Assistant opened over HTTPS. Browsers block motion sensors on plain HTTP. The touchpad works without either.

## Installation

1. [Open Air Pointer in the Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Niptoc&repository=webostv-air-pointer&category=integration), add the repository and select **Download**. You can also add `https://github.com/Niptoc/webostv-air-pointer` as an **Integration** in **Settings → Marketplace → ⋮ → Custom repositories**.
2. Restart Home Assistant.
3. In **Settings → Devices & services → Add integration**, select **Air Pointer for LG webOS TV**. Turn the TV on, enter its IP address, then accept the request shown on the TV.
4. Edit a dashboard, select **Add card**, pick your TV, and choose the suggested **Air Pointer** card.

If the card does not show up in the mobile app, close and reopen the app.

## Update from version 0.1

Version 0.1 borrowed the connection of the LG webOS TV integration. After the update, Home Assistant asks you to pair Air Pointer with the TV once: open the notification or **Settings → Devices & services**. Your cards do not change.

## Card options

```yaml
type: custom:webostv-air-pointer-card
entity: media_player.living_room_tv
name: Living room   # optional title
mode: aim           # or touch
speed: 1            # 0.3 to 3
navigation: true    # Back, Home and Menu buttons
playback: true      # Rewind, Play, Pause and Fast forward buttons
```

All options are in the visual editor. `mode` and `speed` are starting values: each device then remembers its own choice.

## Good to know

- The cursor works in the TV menus and in apps that support the Magic Remote. It does not control devices plugged into HDMI.
- Air Pointer has its own pairing and its own connection to the TV. It connects when a card is shown and disconnects after five minutes without a gesture. The LG webOS TV integration provides the TV entity and the buttons.
- Give the TV a fixed IP address in your router. If the address changes, select **Reconfigure** on the Air Pointer entry.
- To use several TVs, add the integration once for each.
- Users need permission to control the TV entity.
- Developed with an LG OLED55C1 and Android phones. Reports for other models are welcome in the [issues](https://github.com/Niptoc/webostv-air-pointer/issues).

This is an independent project, not affiliated with or endorsed by LG Electronics. [MIT license](LICENSE).
