# Wildfire Intensity Prediction
SCS_3253_095 Group 3 Term project

### Links:
- [Topic proposal](https://docs.google.com/document/d/1Dtnsg8oNT4TprLqoWPzTTLfpYAycxpXHI7XAXRPKLQQ/edit?usp=sharing), submitted on Monday Nov 16. [PDF version](./Planning/SCS_3253%20Group%203%20Term%20Project%20Proposal.pdf) is available in the `/planning` folder.
- [Project outline](./Planning/SCS_3253_Term-Project-Outline.pdf). Contains grading rubric.
- [Project workflow](./Planning/Workflow.md). Covers division of tasks & phases of work.
- [Term Project Report](https://docs.google.com/document/d/1xEQiL2WyqDU7ThbcjbeAchKYtiDLT3vPVt6vfmWWYWY/edit?tab=t.0). Collaborative report (work in progress).
- [Term Project Presentation](https://docs.google.com/presentation/d/1mGRWooegAjG8Avs_bLilTkj8cN3j2QW8MYxg11rfoF0/edit?slide=id.h23ffd181fd3142af_1_0#slide=id.h23ffd181fd3142af_1_0). Collaborative presentation (work in progress).

### Local demo

The demo requires Python 3 and an internet connection for the map projection library. It has no package-installation or build step.

From the repository root, start a local web server:

```bash
python3 -m http.server 8000 --directory demo
```

Open <http://localhost:8000> in a browser. Do not open `demo/index.html` directly with a `file://` URL because the browser must fetch the CSV and JSON data over HTTP.

Stop the server with `Ctrl+C`. If port 8000 is occupied, use another port:

```bash
python3 -m http.server 8080 --directory demo
```

Then open <http://localhost:8080>. See [demo/README.md](./demo/README.md) for the included data, current scope, controls, and model-package notes.
