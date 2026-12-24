# Guelma Server

An Orange Pi 4 Pro at home in Guelma, reachable from Algiers through Tailscale.
Nothing is open to the internet: only devices logged in to the same Tailscale account can connect.

| Part | What it is | On by default |
| --- | --- | --- |
| Homepage | Buttons for everything, plus temperature, memory and storage | yes |
| Courtside | F1, MotoGP and NBA: calendars, results, standings | yes |
| `films` | Jellyfin, for films you own | yes |
| `files` | Syncthing, keeps folders identical on your devices | no |
| `monitor` | Uptime Kuma, alerts when something stops | no |
| `lab` | OWASP Juice Shop, a site built to be hacked | no |
| `jobs` | Runs your Python scripts on a schedule | no |

## Install (once, at home, on the Orange Pi)

**1. Tailscale**

```bash
ls /dev/net/tun
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
sudo ufw allow in on tailscale0
```

If the first line gives an error, stop there: this board's kernel needs fixing first.
Then open the [Tailscale admin page](https://login.tailscale.com/admin/machines), find the Orange Pi and choose
**Disable key expiry**. Install Tailscale on your phone and laptop with the same account.

**2. Get this repo**

```bash
sudo apt install -y gh git curl
gh auth login
gh repo clone mouh2amed/guelma-server ~/guelma-server
cd ~/guelma-server
```

**3. Start**

```bash
./server setup
./server always-on
./server check-data
```

If Tailscale prints a link, open it and turn on HTTPS certificates, then run `./server expose`.
HTTPS puts the machine's name in a public certificate list, so don't give it a private name. The machine stays unreachable.

**4. Test before you travel**

1. Turn off wifi on your phone, turn on Tailscale, and open the address from `./server address`.
2. Run `sudo reboot`, wait three minutes, and open it again.
3. Pull the power, plug it back in, and test a third time.

If all three work, it is ready for Algiers.

## Every day

```bash
./server doctor        # what is broken?
./server add lab       # turn something on
./server remove lab    # turn it off, keep the data
./server help          # everything else
```

From Algiers: `ssh YOUR_USER@ORANGE_PI_NAME`, using the name shown in Tailscale.

**Films:** copy them from the laptop, then set up Jellyfin with `/media/films` and `/media/series`.

```bash
rsync -avP "Film (2020).mkv" YOUR_USER@ORANGE_PI_NAME:guelma-server/media/films/
```

In Jellyfin's playback settings, leave hardware acceleration off. Converting video is too heavy for this board, so use
files your phone plays directly (H.264 video, AAC sound, MP4). Away from home, quality depends on the upload speed in Guelma.

**Desktop:** `./server desktop off` frees memory after the next reboot. `./server desktop on` brings it back.

## Limits of this board

- **4 GB of memory:** run two or three optional parts, not all five.
- **119 GB of storage:** roughly 20 to 40 films. Keep 15% free.
- **Backups are on the same SSD.** If it dies, they die too. Copy them to your laptop once a month:

```bash
rsync -av YOUR_USER@ORANGE_PI_NAME:guelma-server/backups/ ~/guelma-backups/
```

Backups hold settings, app data and `sites/`. They don't include films or the `files/` folder. They contain private data, so never commit them.

- **A power or wifi cut in Guelma takes it offline.** It comes back alone when both return.

## Problems

| What you see | Do this |
| --- | --- |
| Homepage does not open | Is Tailscale on, on this device? Then `./server doctor` |
| Works at home, not on mobile data | You used the home address. Use the one from `./server address` |
| Courtside says a source is not answering | `./server check-data`. The NBA and MotoGP sources are unofficial and sometimes change |
| `port is already allocated` | Another program uses that port: `sudo ss -ltnp` |
| Permission denied with Docker | `sudo usermod -aG docker $USER`, then log out and in |

This repo does not touch your Pi-hole. Leave it as it is.

More: [PROJECTS.md](PROJECTS.md) for what to build next, [docs/SECURITY-LAB.md](docs/SECURITY-LAB.md) to start hacking legally.
