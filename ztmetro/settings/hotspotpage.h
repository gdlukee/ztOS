/* Settings > hotspot: other devices use this phone's internet over Wi-Fi.
 *
 * The work is done by ztos-hotspot.service (usr/local/libexec/ztos-hotspot, on
 * the phones that have it: without it the hub doesn't list this page). This
 * page starts and stops it, keeps the name and password in
 * ~/.config/ztmetro/hotspot, and reads /run/ztos-hotspot/state every second.
 *
 * ZT_HOTSPOT_STATE and ZT_HOTSPOT_TOOL are for --render and the tests.
 * Included by ztsettings.c.
 */
#define HOTSPOT_UNIT	"ztos-hotspot.service"

static struct {
	char state[16], via[12], why[120];	/* what the service says; "" is off */
	int devices;
	char name[36], password[68];		/* as typed */
	char saved_name[36], saved_password[68];
	int focus;				/* the box: 1 name, 2 password, 0 none */
	pid_t job;				/* systemctl, while it runs */
	bool want;				/* what it was asked for */
	char note[120];
} hs;

static bool hs_here(void) {
	const char *tool = getenv("ZT_HOTSPOT_TOOL");
	return access(tool ? tool : "/usr/local/libexec/ztos-hotspot", X_OK) == 0;
}

static void hs_path(char *out, size_t size) {
	const char *home = getenv("HOME");
	snprintf(out, size, "%s/.config/ztmetro/hotspot", home ? home : "");
}

static void hs_load(void) {
	char line[200];
	const char *path = getenv("ZT_HOTSPOT_STATE");
	hs.state[0] = hs.via[0] = hs.why[0] = 0;
	hs.devices = 0;
	FILE *f = fopen(path ? path : "/run/ztos-hotspot/state", "r");
	while (f && fgets(line, sizeof(line), f)) {
		line[strcspn(line, "\n")] = 0;
		if (!strncmp(line, "state=", 6)) snprintf(hs.state, sizeof(hs.state), "%.15s", line + 6);
		else if (!strncmp(line, "via=", 4)) snprintf(hs.via, sizeof(hs.via), "%.11s", line + 4);
		else if (!strncmp(line, "why=", 4)) snprintf(hs.why, sizeof(hs.why), "%.119s", line + 4);
		else if (!strncmp(line, "devices=", 8)) hs.devices = atoi(line + 8);
	}
	if (f) fclose(f);
}

static bool hs_on(void) {
	if (hs.job > 0) return hs.want;
	return !strcmp(hs.state, "on") || !strcmp(hs.state, "starting");
}

static bool hs_changed(void) {
	return strcmp(hs.name, hs.saved_name) || strcmp(hs.password, hs.saved_password);
}

static bool hs_save(void) {
	size_t n = strlen(hs.name), p = strlen(hs.password);
	if (n < 1 || n > 32) {
		snprintf(hs.note, sizeof(hs.note), "The name has to be 1 to 32 letters long.");
		return false;
	}
	if (p < 8) {
		snprintf(hs.note, sizeof(hs.note), "The password needs at least 8 letters or numbers.");
		return false;
	}
	char path[400], temp[420];
	hs_path(path, sizeof(path));
	snprintf(temp, sizeof(temp), "%s.new", path);
	unlink(temp);
	int fd = open(temp, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600);
	FILE *f = fd >= 0 ? fdopen(fd, "w") : NULL;
	bool good = f && fprintf(f, "name=%s\npassword=%s\n", hs.name, hs.password) > 0;
	if (f) good = fclose(f) == 0 && good;
	else if (fd >= 0) close(fd);
	if (!good || rename(temp, path) != 0) {
		unlink(temp);
		snprintf(hs.note, sizeof(hs.note), "That could not be saved.");
		return false;
	}
	snprintf(hs.saved_name, sizeof(hs.saved_name), "%s", hs.name);
	snprintf(hs.saved_password, sizeof(hs.saved_password), "%s", hs.password);
	return true;
}

/* what was saved, or the first time a name and a password made up here */
static void hs_open(bool keep) {
	char path[400], line[200];
	hs_path(path, sizeof(path));
	hs.name[0] = hs.password[0] = hs.saved_name[0] = hs.saved_password[0] = hs.note[0] = 0;
	hs.focus = 0;
	FILE *f = fopen(path, "r");
	while (f && fgets(line, sizeof(line), f)) {
		line[strcspn(line, "\n")] = 0;
		if (!strncmp(line, "name=", 5)) snprintf(hs.saved_name, sizeof(hs.saved_name), "%.32s", line + 5);
		else if (!strncmp(line, "password=", 9)) snprintf(hs.saved_password, sizeof(hs.saved_password), "%.63s", line + 9);
	}
	if (f) fclose(f);
	snprintf(hs.name, sizeof(hs.name), "%s", hs.saved_name);
	snprintf(hs.password, sizeof(hs.password), "%s", hs.saved_password);
	if (!hs.name[0]) {
		char host[24] = "phone";
		gethostname(host, sizeof(host) - 1);
		snprintf(hs.name, sizeof(hs.name), "ztOS %s", host);
	}
	if (!hs.password[0]) {
		/* (nothing in it that reads like another letter: it is typed off this screen) */
		static const char letters[] = "abcdefghjkmnpqrstuvwxyz23456789";	/* 31 */
		int n = 0;
		unsigned char r;
		while (n < 10 && getrandom(&r, 1, 0) == 1) {
			if (r < 31 * 8) hs.password[n++] = letters[r % 31];
		}
		hs.password[n] = 0;
	}
	if (keep && hs_changed()) hs_save();	/* made up here: the same ones the next time */
	hs_load();
}

static void hs_tick(void) {
	char was[sizeof(hs.state)], via[sizeof(hs.via)];
	int devices = hs.devices, status;
	pid_t job = hs.job;
	snprintf(was, sizeof(was), "%s", hs.state);
	snprintf(via, sizeof(via), "%s", hs.via);
	if (hs.job > 0 && waitpid(hs.job, &status, WNOHANG) == hs.job) {
		hs.job = 0;
		zmc_busy(false);
		if (!WIFEXITED(status) || WEXITSTATUS(status) != 0) {
			snprintf(hs.note, sizeof(hs.note), "ztOS could not turn it %s.", hs.want ? "on" : "off");
		}
	}
	hs_load();
	if (job != hs.job || strcmp(was, hs.state) || strcmp(via, hs.via) || devices != hs.devices) zmc_redraw();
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
	hs_unfocus();
	hs.note[0] = 0;
	if (hs_on()) {
		hs_ask("stop", false);
	} else if (!hs_changed() || hs_save()) {
		hs_ask("start", true);
	}
}

static void hs_save_asked(void) {
	bool on = hs_on();
	hs_unfocus();
	hs.note[0] = 0;
	if (hs.job > 0 || !hs_save()) return;
	if (on) hs_ask("restart", true);
	else snprintf(hs.note, sizeof(hs.note), "Saved.");
}

static void hs_typed(const char *text) {
	char *field = hs.focus == 1 ? hs.name : hs.password;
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
		snprintf(out, size, "on, nobody connected");
	} else {
		snprintf(out, size, "on, %d device%s", hs.devices, hs.devices == 1 ? "" : "s");
	}
}

static double draw_hotspot(cairo_t *cr) {
	double y = zmc_header(cr, "hotspot"), w = zmc.width - 2 * MARGIN;
	char line[80];
	y = zmc_switch(cr, y, "Share this phone's internet", hs_on(), ACT_HOTSPOT);
	hs_summary(line, sizeof(line));
	y = zmc_field(cr, y, "Status", line);
	if (!strcmp(hs.state, "on") && hs.job <= 0) {
		y = zmc_field(cr, y, "Internet from", !strcmp(hs.via, "wifi") ? "Wi-Fi" :
			!strcmp(hs.via, "data") ? "mobile data: this uses up your plan" :
			!strcmp(hs.via, "vpn") ? "a VPN" : "nowhere, the phone isn't connected");
	}
	const char *said = hs.note[0] ? hs.note : !strcmp(hs.state, "failed") && hs.job <= 0 ? hs.why : "";
	if (said[0]) {
		zmc_accent(cr);
		y += zmc_text(cr, said, FONT_REGULAR, 15, MARGIN, y, w) + 16;
	}
	y = zmc_textbox(cr, y, "Name", hs.name, hs.focus == 1, ACT_HOTSPOT_BOX, 1);
	y = zmc_textbox(cr, y, "Password", hs.password, hs.focus == 2, ACT_HOTSPOT_BOX, 2);
	if (hs_changed()) {
		y = zmc_entry(cr, y, "save", hs_on() ? "devices have to join again" : "keep this name and password",
			hs.job > 0 ? ACT_NONE : ACT_HOTSPOT_SAVE, 0);
	}
	cairo_set_source_rgb(cr, 0.6, 0.6, 0.6);
	y += zmc_text(cr, "Uses Wi-Fi when the phone is connected to it, and mobile data when it isn't. "
		"Turns itself off after 10 minutes with nobody connected.", FONT_REGULAR, 14, MARGIN, y, w);
	return y + 20;
}
