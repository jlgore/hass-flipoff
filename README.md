# FlipOff Home Assistant Add-ons

Home Assistant add-on repository for FlipOff.

## Included Add-ons

- `flipoff_pairing`: device-code style pairing service for the FlipOff TV app

## Install

1. Open the Home Assistant Add-on Store.
2. Add this repository as a custom repository.
3. Install `FlipOff Pairing`.
4. Start the add-on.
5. Open the FlipOff TV app and continue onboarding.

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
