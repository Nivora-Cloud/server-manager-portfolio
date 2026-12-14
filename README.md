# Server Manager — Infrastructure Engineering Samples

Selected Python modules from a cross-platform desktop application for remote server administration, Docker deployments and infrastructure configuration. The full desktop UI and operational services remain private.

| Module | Engineering focus |
| --- | --- |
| sizefmt | Docker disk-size parsing and SI/IEC formatting |
| progress_markers | Progress and error signals from streamed Compose output |
| tls_derivation | Local/cloud TLS configuration decisions |
| secret_masker | Heuristic redaction of sensitive diagnostic fields |
| timefmt | Timezone-aware timestamp presentation |

## Run locally

Python 3.11 or newer. No third-party runtime packages required.

```sh
python -m unittest discover -s tests -v
```

These modules operate on synthetic input and do not connect to servers, run Docker commands, or access credentials. Secret redaction is heuristic and shallow for mappings, not a comprehensive data-loss prevention solution. Original deployments, customer configurations and Git history are excluded.

Source is available for portfolio review; no open-source license is granted.

[Mahir Serdar](https://github.com/mahir-serdar) · [Nivora Cloud](https://github.com/Nivora-Cloud)
