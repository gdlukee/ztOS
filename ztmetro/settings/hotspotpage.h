/* Settings > hotspot: other devices use this phone's internet over Wi-Fi.
 *
 * Three pages:
 *   hotspot   the switch, how it stands, the name and password to read out,
 *             and who is on;
 *   guest     one of them: its name, addresses and data, remove it or block it;
 *   setup     the name, password, band, mobile data or not, who is blocked.
 *
 * The work is done by ztos-hotspot.service (usr/local/libexec/ztos-hotspot, on
 * the phones that have it: without it the hub doesn't list this page). It says
 * how it stands in /run/ztos-hotspot/state and who is on in guests beside it,
 * read here every second; it is told through ~/.config/ztmetro/hotspot, and
 * for sending one away, a MAC in ztos-hotspot-kick in the runtime folder.
 *
 * ZT_HOTSPOT_RUN (its folder) and ZT_HOTSPOT_TOOL are for --render and the
 * tests. Included by ztsettings.c.
 */
#define HOTSPOT_UNIT	"ztos-hotspot.service"
#define HS_GUESTS	16
#define HS_BLOCKS	32

struct hs_settings {
	char name[36], password[68];
	int band;		/* 0 is 2.4 GHz, 1 is 5 */
	bool no_data;		/* guests may not use mobile data */
};
struct hs_guest {
	char mac[18], ip[16], name[40];
	unsigned long long down, up;
};

static struct {
	char state[16], via[12], band[8], why[120];	/* what the service says; "" is off */
	int devices;
	struct hs_guest guests[HS_GUESTS];
	int n_guests;
	struct hs_settings typed, saved;	/* on the setup page, and in the file */
	struct { char mac[18], name[40]; } blocks[HS_BLOCKS];
	int n_blocks;
	char guest[18];				/* the MAC on the guest page */
	int focus;				/* the box: 1 name, 2 password, 0 none */
	pid_t job;				/* systemctl, while it runs */
	pid_t ending;				/* the same, once the hotspot is off but systemctl isn't done */
	bool want;				/* what it was asked for */
	char note[120];
} hs;

static bool hs_here(void) {
	const char *tool = getenv("ZT_HOTSPOT_TOOL");
	return access(tool ? tool : "/usr/local/libexec/ztos-hotspot", X_OK) == 0;
}

static FILE *hs_file(const char *name) {
	const char *run = getenv("ZT_HOTSPOT_RUN");
	char path[300];
	snprintf(path, sizeof(path), "%s/%s", run ? run : "/run/ztos-hotspot", name);
	return fopen(path, "r");
}

static void hs_path(char *out, size_t size) {
	const char *home = getenv("HOME");
	snprintf(out, size, "%s/.config/ztmetro/hotspot", home ? home : "");
}

/* a MAC, and nothing else: it goes into files the service reads */
static bool hs_mac_good(const char *mac) {
	if (strlen(mac) != 17) return false;
	for (int i = 0; i < 17; i++) {
		if (i % 3 == 2 ? mac[i] != ':' : !strchr("0123456789abcdef", mac[i])) return false;
	}
	return true;
}

static void hs_load(void) {
	char line[300];
	hs.state[0] = hs.via[0] = hs.band[0] = hs.why[0] = 0;
	hs.devices = hs.n_guests = 0;
	FILE *f = hs_file("state");
	while (f && fgets(line, sizeof(line), f)) {
		line[strcspn(line, "\n")] = 0;
		if (!strncmp(line, "state=", 6)) snprintf(hs.state, sizeof(hs.state), "%.15s", line + 6);
		else if (!strncmp(line, "via=", 4)) snprintf(hs.via, sizeof(hs.via), "%.11s", line + 4);
		else if (!strncmp(line, "band=", 5)) snprintf(hs.band, sizeof(hs.band), "%.7s", line + 5);
		else if (!strncmp(line, "why=", 4)) snprintf(hs.why, sizeof(hs.why), "%.119s", line + 4);
		else if (!strncmp(line, "devices=", 8)) hs.devices = atoi(line + 8);
	}
	if (f) fclose(f);
	f = hs_file("guests");
	while (f && hs.n_guests < HS_GUESTS && fgets(line, sizeof(line), f)) {
		line[strcspn(line, "\n")] = 0;
		struct hs_guest *g = &hs.guests[hs.n_guests];
		char *rest = line, *mac = strsep(&rest, "|"), *ip = strsep(&rest, "|"), *name = strsep(&rest, "|"),
			*down = strsep(&rest, "|"), *up = strsep(&rest, "|");
		if (!up || !hs_mac_good(mac)) continue;
		snprintf(g->mac, sizeof(g->mac), "%s", mac);
		snprintf(g->ip, sizeof(g->ip), "%.15s", ip);
		snprintf(g->name, sizeof(g->name), "%.39s", name[0] ? name : "unnamed device");
		g->down = strtoull(down, NULL, 10);
		g->up = strtoull(up, NULL, 10);
		hs.n_guests++;
	}
	if (f) fclose(f);
}

static bool hs_on(void) {
	if (hs.job > 0) return hs.want;
	return !strcmp(hs.state, "on") || !strcmp(hs.state, "starting");
}

static bool hs_changed(void) {
	return strcmp(hs.typed.name, hs.saved.name) || strcmp(hs.typed.password, hs.saved.password) ||
		hs.typed.band != hs.saved.band || hs.typed.no_data != hs.saved.no_data;
}

/* the file, from what was saved and who is blocked (not from what is half typed) */
static bool hs_write(void) {
	char path[400], temp[420];
	hs_path(path, sizeof(path));
	snprintf(temp, sizeof(temp), "%s.new", path);
	unlink(temp);
	int fd = open(temp, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
	FILE *f = fd >= 0 ? fdopen(fd, "w") : NULL;
	if (f) {
		fprintf(f, "name=%s\npassword=%s\nband=%s\ndata=%s\n", hs.saved.name, hs.saved.password,
			hs.saved.band ? "5" : "2.4", hs.saved.no_data ? "no" : "yes");
		for (int i = 0; i < hs.n_blocks; i++) fprintf(f, "block=%s|%s\n", hs.blocks[i].mac, hs.blocks[i].name);
		bool good = !ferror(f);
		if (fclose(f) == 0 && good && rename(temp, path) == 0) return true;
	} else if (fd >= 0) {
		close(fd);
	}
	unlink(temp);
	snprintf(hs.note, sizeof(hs.note), "That could not be saved.");
	return false;
}

static bool hs_save(void) {
	size_t n = strlen(hs.typed.name), p = strlen(hs.typed.password);
	if (n < 1 || n > 32) {
		snprintf(hs.note, sizeof(hs.note), "The name has to be 1 to 32 letters long.");
		return false;
	}
	if (p < 8) {
		snprintf(hs.note, sizeof(hs.note), "The password needs at least 8 letters or numbers.");
		return false;
	}
	struct hs_settings before = hs.saved;
	hs.saved = hs.typed;
	if (hs_write()) return true;
	hs.saved = before;
	return false;
}

/* what was saved, or the first time a name and a password made up here */
static void hs_open(bool keep) {
	char path[400], line[300];
	hs_path(path, sizeof(path));
	memset(&hs.saved, 0, sizeof(hs.saved));
	hs.note[0] = 0;
	hs.focus = hs.n_blocks = 0;
	FILE *f = fopen(path, "r");
	while (f && fgets(line, sizeof(line), f)) {
		line[strcspn(line, "\n")] = 0;
		if (!strncmp(line, "name=", 5)) snprintf(hs.saved.name, sizeof(hs.saved.name), "%.32s", line + 5);
		else if (!strncmp(line, "password=", 9)) snprintf(hs.saved.password, sizeof(hs.saved.password), "%.63s", line + 9);
		else if (!strncmp(line, "band=", 5)) hs.saved.band = line[5] == '5';
		else if (!strncmp(line, "data=", 5)) hs.saved.no_data = !strcmp(line + 5, "no");
		else if (!strncmp(line, "block=", 6) && hs.n_blocks < HS_BLOCKS) {
			char *name = strchr(line, '|');
			if (name) *name++ = 0;
			if (!hs_mac_good(line + 6)) continue;
			snprintf(hs.blocks[hs.n_blocks].mac, sizeof(hs.blocks[0].mac), "%s", line + 6);
			snprintf(hs.blocks[hs.n_blocks++].name, sizeof(hs.blocks[0].name), "%.39s", name ? name : "");
		}
	}
	if (f) fclose(f);
	hs.typed = hs.saved;
	if (!hs.typed.name[0]) {
		char host[24] = "phone";
		gethostname(host, sizeof(host) - 1);
		snprintf(hs.typed.name, sizeof(hs.typed.name), "ztOS %s", host);
	}
	if (!hs.typed.password[0]) {
		/* (nothing in it that reads like another letter: it is typed off this screen) */
		static const char letters[] = "abcdefghjkmnpqrstuvwxyz23456789";	/* 31 */
		int n = 0;
		unsigned char r;
		while (n < 10 && getrandom(&r, 1, 0) == 1) {
			if (r < 31 * 8) hs.typed.password[n++] = letters[r % 31];
		}
		hs.typed.password[n] = 0;
	}
	if (keep && hs_changed()) hs_save();	/* made up here: the same ones the next time */
	hs_load();
}

static void hs_tick(void) {
	static char seen[HS_GUESTS * 90 + 200];
	char now[sizeof(seen)];
	pid_t job = hs.job;
	int status;
	if (hs.job > 0 && waitpid(hs.job, &status, WNOHANG) == hs.job) {
		hs.job = 0;
		zmc_busy(false);
		if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) {
			snprintf(hs.note, sizeof(hs.note), "ztOS could not turn it %s.", hs.want ? "on" : "off");
		}
	}
	hs_load();
	if (hs.ending > 0 && waitpid(hs.ending, NULL, WNOHANG) != 0) hs.ending = 0;
	if (hs.job > 0 && !hs.want && !hs.state[0] && hs.ending <= 0) {
		/* it's off. the service still looks after the phone's own Wi-Fi for a moment */
		hs.ending = hs.job;
		hs.job = 0;
		zmc_busy(false);
	}
	/* looked at more often while it changes */
	static bool quick;
	bool changing = hs.job > 0 || !strcmp(hs.state, "starting") || !strcmp(hs.state, "stopping");
	if (quick != changing) zmc_every(changing ? 250 : 1000, hs_tick);
	quick = changing;
	/* drawn again only when something is different */
	size_t at = (size_t)snprintf(now, sizeof(now), "%s %s %s %d %s", hs.state, hs.via, hs.band, hs.devices, hs.why);
	for (int i = 0; i < hs.n_guests && at < sizeof(now); i++) {
		at += (size_t)snprintf(now + at, sizeof(now) - at, "|%s %s %s %llu %llu", hs.guests[i].mac, hs.guests[i].ip,
			hs.guests[i].name, hs.guests[i].down / 100000, hs.guests[i].up / 100000);
	}
	if (job != hs.job || strcmp(seen, now)) {
		snprintf(seen, sizeof(seen), "%s", now);
		zmc_redraw();
	}
}

static void hs_ask(const char *verb, bool want) {
	if (hs.job > 0) return;
	hs.note[0] = 0;
	hs.want = want;
	hs.job = fork();
	if (hs.job == 0) {
		execlp("systemctl", "systemctl", verb, HOTSPOT_UNIT, (char *)NULL);
		_exit(127);
	}
	if (hs.job > 0) zmc_busy(true);
	zmc_every(1000, hs_tick);
}

static void hs_unfocus(void) {
	if (hs.focus) zmc_keyboard(false);
	hs.focus = 0;
}

static void hs_toggle(void) {
	if (hs.job > 0) return;
	hs.note[0] = 0;
	if (hs_on()) hs_ask("stop", false);
	else hs_ask("start", true);
}

static void hs_save_asked(void) {
	/* (mobile data or not counts at once, the others when it starts again) */
	bool again = hs_on() && (strcmp(hs.typed.name, hs.saved.name) || strcmp(hs.typed.password, hs.saved.password) ||
		hs.typed.band != hs.saved.band);
	hs_unfocus();
	hs.note[0] = 0;
	if (hs.job > 0 || !hs_save()) return;
	if (again) hs_ask("restart", true);
	snprintf(hs.note, sizeof(hs.note), "Saved.");
}

static struct hs_guest *hs_guest_now(void) {
	for (int i = 0; i < hs.n_guests; i++) {
		if (!strcmp(hs.guests[i].mac, hs.guest)) return &hs.guests[i];
	}
	return NULL;
}

/* sent away once: it may join again */
static void hs_kick(void) {
	char path[300];
	runtime_file(path, sizeof(path), "ztos-hotspot-kick");
	FILE *f = hs_guest_now() ? fopen(path, "w") : NULL;
	if (!f) return;
	fprintf(f, "%s\n", hs.guest);
	fclose(f);
}

static void hs_block(void) {
	struct hs_guest *g = hs_guest_now();
	if (!g) return;
	if (hs.n_blocks == HS_BLOCKS) {
		snprintf(hs.note, sizeof(hs.note), "The list is full. Unblock one in setup first.");
		return;
	}
	snprintf(hs.blocks[hs.n_blocks].mac, sizeof(hs.blocks[0].mac), "%s", g->mac);
	snprintf(hs.blocks[hs.n_blocks].name, sizeof(hs.blocks[0].name), "%s", g->name);
	hs.n_blocks++;
	if (!hs_write()) hs.n_blocks--;
}

static void hs_unblock(int i) {
	if (i < 0 || i >= hs.n_blocks) return;
	memmove(&hs.blocks[i], &hs.blocks[i + 1], sizeof(hs.blocks[0]) * (size_t)(hs.n_blocks - i - 1));
	hs.n_blocks--;
	hs_write();
}

static void hs_typed(const char *text) {
	char *field = hs.focus == 1 ? hs.typed.name : hs.typed.password;
	size_t len = strlen(field), add = strlen(text), max = hs.focus == 1 ? 32 : 63;
	hs.note[0] = 0;
	if (text[0] == '\b') {
		while (len && ((unsigned char)field[--len] & 0xc0) == 0x80) { }	/* (a whole letter) */
		field[len] = 0;
	} else if (text[0] == '\n') {
		if (hs.focus == 1) hs.focus = 2;
		else hs_unfocus();
	} else if (len + add <= max && (unsigned char)text[0] >= ' ') {
		for (const char *c = text; hs.focus == 2 && *c; c++) {
			if (*c < ' ' || *c > '~') return;	/* Wi-Fi passwords are plain letters */
		}
		memcpy(field + len, text, add + 1);
	}
}

static void hs_summary(char *out, size_t size) {
	if (hs.job > 0 || !strcmp(hs.state, "starting") || !strcmp(hs.state, "stopping")) {
		bool on = hs.job > 0 ? hs.want : !strcmp(hs.state, "starting");
		snprintf(out, size, on ? "turning on..." : "turning off...");
	} else if (strcmp(hs.state, "on")) {
		snprintf(out, size, "off");
	} else if (!hs.devices) {
		snprintf(out, size, "on, no guests");
	} else {
		snprintf(out, size, "on, %d guest%s", hs.devices, hs.devices == 1 ? "" : "s");
	}
}

static const char *hs_size(char out[24], unsigned long long bytes) {
	if (bytes < 1000000) snprintf(out, 24, "%.1f MB", bytes < 50000 ? 0 : bytes / 1e6);
	else if (bytes < 1000000000ULL) snprintf(out, 24, "%.0f MB", bytes / 1e6);
	else snprintf(out, 24, "%.2f GB", bytes / 1e9);
	return out;
}

static double hs_said(cairo_t *cr, double y, const char *said) {
	if (!said[0]) return y;
	zmc_accent(cr);
	return y + zmc_text(cr, said, FONT_REGULAR, 15, MARGIN, y, zmc.width - 2 * MARGIN) + 16;
}

static double hs_grey(cairo_t *cr, double y, const char *text) {
	cairo_set_source_rgb(cr, 0.6, 0.6, 0.6);
	return y + zmc_text(cr, text, FONT_REGULAR, 14, MARGIN, y, zmc.width - 2 * MARGIN) + 16;
}

static double draw_hotspot(cairo_t *cr) {
	double y = zmc_header(cr, "hotspot");
	bool on = !strcmp(hs.state, "on") && hs.job <= 0;
	char line[80], size[24];
	y = zmc_switch(cr, y, "Share this phone's internet", hs_on(), ACT_HOTSPOT);
	hs_summary(line, sizeof(line));
	y = zmc_field(cr, y, "Status", line);
	if (on) {
		y = zmc_field(cr, y, "Internet from", !strcmp(hs.via, "wifi") ? "Wi-Fi" :
			!strcmp(hs.via, "data") ? (hs.saved.no_data ? "nowhere: Wi-Fi is gone, and mobile data is off for guests" :
				"mobile data: this uses up your plan") :
			!strcmp(hs.via, "vpn") ? "a VPN" : "nowhere, the phone isn't connected");
	}
	y = hs_said(cr, y, hs.note[0] ? hs.note : !strcmp(hs.state, "failed") && hs.job <= 0 ? hs.why : "");
	y = zmc_field(cr, y, "Name", hs.saved.name);
	y = zmc_field(cr, y, "Password", hs.saved.password);
	for (int i = 0; on && i < hs.n_guests; i++) {
		if (i == 0) {
			cairo_set_source_rgb(cr, 0.6, 0.6, 0.6);
			zmc_text(cr, "Guests", FONT_REGULAR, 13, MARGIN, y, 0);
			y += 22;
		}
		snprintf(line, sizeof(line), "%s used", hs_size(size, hs.guests[i].down + hs.guests[i].up));
		y = zmc_entry(cr, y, hs.guests[i].name, line, ACT_HOTSPOT_GUEST, i);
	}
	y = zmc_entry(cr, y, "setup", "name, password, band, mobile data, blocked", ACT_OPEN_PAGE, PAGE_HOTSPOT_SETUP);
	return hs_grey(cr, y, "Turns itself off after 10 minutes without guests.") + 4;
}

static double draw_hotspot_guest(cairo_t *cr) {
	static struct hs_guest last;	/* (kept while it says that it left) */
	double y = zmc_header(cr, "guest");
	struct hs_guest *g = hs_guest_now();
	char line[90], a[24], b[24];
	if (g) last = *g;
	if (strcmp(last.mac, hs.guest)) return y;
	zmc_fg(cr);
	y += zmc_text(cr, last.name, FONT_SEMILIGHT, 26, MARGIN, y, zmc.width - 2 * MARGIN) + 14;
	snprintf(line, sizeof(line), "%s down, %s up since it joined", hs_size(a, last.down), hs_size(b, last.up));
	y = zmc_field(cr, y, "Data", line);
	y = zmc_field(cr, y, "IP address", last.ip[0] ? last.ip : "none yet");
	y = zmc_field(cr, y, "MAC address", last.mac);
	y = hs_said(cr, y, hs.note);
	if (!g) return hs_grey(cr, y, "This device isn't connected any more.");
	y = zmc_entry(cr, y, "remove", "it can join again", ACT_HOTSPOT_KICK, 0);
	y = zmc_entry(cr, y, "block", "it can't join until you unblock it in setup", ACT_HOTSPOT_BLOCK, 0);
	return hs_grey(cr, y, "A device can change its MAC address and get around a block. A new password always keeps it out.");
}

static const char *const HS_BANDS[] = { "2.4 GHz: works with every device", "5 GHz: faster, reaches less far" };

static double draw_hotspot_setup(cairo_t *cr) {
	double y = zmc_header(cr, "setup");
	y = zmc_textbox(cr, y, "Name", hs.typed.name, hs.focus == 1, ACT_HOTSPOT_BOX, 1);
	y = zmc_textbox(cr, y, "Password", hs.typed.password, hs.focus == 2, ACT_HOTSPOT_BOX, 2);
	y = picker(cr, y, "Band", HS_BANDS, 2, hs.typed.band, ACT_HOTSPOT_BAND);
	if (hs.saved.band && !strcmp(hs.state, "on") && !strcmp(hs.band, "2.4")) {
		y = hs_grey(cr, y, "5 GHz didn't work here right now, so it's on 2.4 GHz.");
	}
	y = zmc_switch(cr, y, "Guests may use mobile data", !hs.typed.no_data, ACT_HOTSPOT_DATA);
	y = hs_said(cr, y, hs.note);
	if (hs_changed()) {
		y = zmc_entry(cr, y, "save", hs_on() ? "guests may have to join again" : "keep these settings",
			hs.job > 0 ? ACT_NONE : ACT_HOTSPOT_SAVE, 0);
	}
	for (int i = 0; i < hs.n_blocks; i++) {
		if (i == 0) {
			cairo_set_source_rgb(cr, 0.6, 0.6, 0.6);
			zmc_text(cr, "Blocked: tap one to let it join again", FONT_REGULAR, 13, MARGIN, y, 0);
			y += 22;
		}
		y = zmc_entry(cr, y, hs.blocks[i].name[0] ? hs.blocks[i].name : "unnamed device", hs.blocks[i].mac,
			ACT_HOTSPOT_UNBLOCK, i);
	}
	return hs_grey(cr, y, "The security is WPA2.") + 4;
}
