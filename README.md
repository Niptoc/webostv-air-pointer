# Air Pointer for LG webOS TV

**English** · [Français](README.fr.md)

Move the cursor of your LG TV by moving your phone, like the Magic Remote does. The integration comes with its dashboard card: nothing else to install, and no new pairing with the TV.

- **Aim**: hold the pad and move the phone. The gyroscope moves the cursor, and gravity keeps the gesture straight when the phone is tilted.
- **Touchpad**: slide a finger, like on a laptop. Works on any touch screen.
- **Tap** to click.
- Back, Home, Menu and playback buttons, which you can hide.
- Moves are sent as they happen and paced at up to 60 steps per second, so the cursor glides even on uneven Wi-Fi.
- English and French.

## Requirements

- Home Assistant 2026.11 or later.
- The TV set up with the built-in [LG webOS TV](https://www.home-assistant.io/integrations/webostv) integration.
- For **Aim**: a phone with a gyroscope, and Home Assistant opened over HTTPS. Browsers block motion sensors on plain HTTP. The touchpad works without either.

## Installation

1. [Open Air Pointer in the Marketplace](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Niptoc&repository=webostv-air-pointer&category=integration), add the repository and select **Download**. You can also add `https://github.com/Niptoc/webostv-air-pointer` as an **Integration** in **Settings → Marketplace → ⋮ → Custom repositories**.
2. Restart Home Assistant.
3. In **Settings → Devices & services → Add integration**, select **Air Pointer for LG webOS TV**.
4. Edit a dashboard, select **Add card**, pick your TV, and choose the suggested **Air Pointer** card.

If the card does not show up in the mobile app, close and reopen the app.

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
- The integration uses the connection that the LG webOS TV integration already has with the TV. That connection is not a public interface, so a Home Assistant update may require an update here.
- Users need permission to control the TV entity.
- Developed with an LG OLED55C1 and Android phones. Reports for other models are welcome in the [issues](https://github.com/Niptoc/webostv-air-pointer/issues).

This is an independent project, not affiliated with or endorsed by LG Electronics. [MIT license](LICENSE).
