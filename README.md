# FlipOff Home Assistant Add-ons

Home Assistant add-on repository for FlipOff.

[![Open your Home Assistant instance and show the add add-on repository dialog with a specific repository URL pre-filled.](https://my.home-assistant.io/badges/supervisor_add_addon_repository.svg)](https://my.home-assistant.io/redirect/supervisor_add_addon_repository/?repository_url=https%3A%2F%2Fgithub.com%2Fjlgore%2Fhass-flipoff)

## Included Add-ons

- `flipoff_pairing`: device-code style pairing service for the FlipOff TV app

## Install

1. Click the `Add to Home Assistant` button above, or open the Home Assistant Add-on Store and add `https://github.com/jlgore/hass-flipoff` as a custom repository.
2. Install `FlipOff Pairing`.
3. Start the add-on.
4. Open the FlipOff TV app and continue onboarding.

## Direct Repository URL

`https://github.com/jlgore/hass-flipoff`

## Repository Layout

```text
hass-flipoff/
├── repository.yaml
└── flipoff_pairing/
    ├── config.yaml
    ├── Dockerfile
    ├── run.sh
    └── app/
```

## Development

The add-on service is a small FastAPI app packaged for Home Assistant Supervisor.
This repo is intentionally separate from the Expo TV app so add-on packaging,
documentation, and releases can stay focused on Home Assistant users.
