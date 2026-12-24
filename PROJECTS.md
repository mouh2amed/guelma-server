# Projects

One at a time. Finish the first line that is not done before opening another.

## Built, waiting for the board

- [ ] **Homepage and Courtside:** `./server setup`
- [ ] **Films:** set up Jellyfin and add one film
- [ ] **HealthBar:** copy it to `sites/healthbar/`
- [ ] **Hacking lab:** `./server add lab`, then [the lab guide](docs/SECURITY-LAB.md)
- [ ] **File sync:** `./server add files`. In Syncthing, set a password first, then share a folder stored in `/files`.
      On the laptop, use the address `tcp://ORANGE_PI_NAME:22000`
- [ ] **Alerts:** `./server add monitor`, then watch `http://hub:8090/api/status`
- [ ] **Python jobs:** `./server add jobs`, then edit `jobs/jobs.json`

## To build next, best first

1. **RPA 2024 spectrum tool.** Choose zone, site and building, see the design spectrum. Goes in `sites/rpa/`.
   Needs the formulas and coefficients typed from the official document and checked by hand. Useful for the PhD and the CV.
2. **PhD paper alert.** A daily job that searches arXiv and Crossref for "response spectrum uncertainty" and lists new papers.
3. **French drill.** A page with one Campus France interview question a day, a timer and a voice recorder.
4. **Deadline board.** 15 January and every other date, in one page.
5. **Race weekend alert.** A phone message one hour before F1 qualifying and the race, using Courtside's calendar.
6. **Film diary.** What you watched, a rating and one line about it.
7. **Guelma weather log.** Daily data, then a small forecasting model. A good first machine-learning project that runs all year.
8. **Earthquake log.** A job that records earthquakes around Algeria from the USGS public feed and maps them.
9. **Build diary videos.** Film each step of this server for your channel.

## Not on this board

- **Heavy OpenSees or SAP2000 runs:** use the laptop.
- **Training deep learning models:** use Kaggle or Colab, which give free GPU time.
- **Nextcloud, GitLab, Windows machines:** too heavy for 4 GB.
- **Anything open to the public internet:** not from the home network.
