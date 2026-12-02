# SI 507 Music Library Search

The check-in prototype reads track metadata from the Free Music Archive (FMA).

## Run the prototype

With Python 3 and curl installed:

```sh
curl -fL https://os.unil.cloud.switch.ch/fma/fma_metadata.zip -o fma_metadata.zip
python3 preview.py fma_metadata.zip
```

The download is 342 MiB. The script streams the CSV directly from the ZIP.

Source: [FMA by Defferrard et al.](https://github.com/mdeff/fma#data).
