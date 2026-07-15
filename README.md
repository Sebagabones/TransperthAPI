# Transperth API

uses webscraping to return current train locations from lines
can use proxies to prevent too many requests

### Adding proxies

add .env to project root
add line
```
PROXY_LIST="(IP):(PORT):(USERNAME):(PASSWORD),..."
```