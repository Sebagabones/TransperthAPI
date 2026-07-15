# Transperth API

Uses webscraping to return current train locations from lines. The API can use proxies to prevent too many requests

### Running API

```
python3 train_api.py
```
the api can then be accessed at localhost:8000 with an interactable demo at /docs

### Adding proxies

add .env to project root
add line
```
PROXY_LIST="(IP):(PORT):(USERNAME):(PASSWORD),..."
```

