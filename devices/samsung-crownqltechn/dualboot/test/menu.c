/* The start menu's real code on a pretend phone: see menu.sh */
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stdint.h>
#include <stdbool.h>
typedef uint32_t u32; typedef uint8_t u8; typedef unsigned long ulong;
#define ARRAY_SIZE(a) ((int)(sizeof(a) / sizeof *(a)))
#define max(a, b) ((a) > (b) ? (a) : (b))
#define min(a, b) ((a) < (b) ? (a) : (b))
#define VIDEO_BPP32 5
#define __maybe_unused
#define UCLASS_VIDEO 1
#define UCLASS_GPIO 2
#define CMD_RET_USAGE -1
#define CMD_RET_FAILURE 1
#define SHA1_SUM_LEN 20
#define U_BOOT_VERSION "U-Boot 2023.01-rc2"
#define U_BOOT_CMD(...)
struct video_priv { void *fb; int line_length, xsize, ysize, bpix; };
struct udevice { int id; };
struct cmd_tbl;
struct ops { int (*get_value)(struct udevice *, unsigned); };
static struct video_priv V;
static struct udevice screen = { 0 }, pon = { 1 }, gpios = { 2 };
static ulong now;
static const char *plan;
static char os[20];
static int frames;
/* PLAN: "P100-200 D300-400 U500-600", times in ms */
static bool pressed(char want)
{
	const char *p = plan; int a, b, n; char k;
	while (sscanf(p, "%c%d-%d %n", &k, &a, &b, &n) == 3) {
		if (k == want && now >= a && now < b) return true;
		p += n;
		if (!*p) break;
	}
	return false;
}
static int value(struct udevice *d, unsigned l)
{
	if (d->id == 2) return getenv("NO_UP") ? 0 : l == 5 ? !pressed('U') : 1;
	return pressed(l ? 'D' : 'P');
}
static struct ops O = { value };
#define gpio_get_ops(d) (&O)
static void *dev_get_uclass_priv(struct udevice *d) { return &V; }
static int uclass_first_device_err(int c, struct udevice **d) { *d = &screen; return 0; }
static int uclass_get_device_by_name(int c, const char *n, struct udevice **d) { *d = strstr(n, "pon") ? &pon : &gpios; return 0; }
static ulong get_timer(ulong b) { return now - b; }
static void mdelay(int m) { now += m; }
static ulong dectoul(const char *s, void *e) { return strtoul(s, 0, 10); }
static ulong hextoul(const char *s, void *e) { return strtoul(s, 0, 16); }
static void video_sync(struct udevice *d, int f)
{
	char n[200]; FILE *o; u32 *p = V.fb; int i;
	if (!getenv("PIC")) return;
	sprintf(n, "%s/f%02d.ppm", getenv("PIC"), frames++);
	o = fopen(n, "wb");
	fprintf(o, "P6 %d %d 255\n", V.xsize, V.ysize);
	for (i = 0; i < V.xsize * V.ysize; i++) { fputc(p[i] >> 16, o); fputc(p[i] >> 8, o); fputc(p[i], o); }
	fclose(o);
}
static int env_set(const char *n, const char *v) { if (!strcmp(n, "os")) strcpy(os, v); return 0; }
static ulong env_get_hex(const char *n, ulong d) { return 4096; }
static void *map_sysmem(ulong a, ulong l) { return (void *)a; }
/* a pretend boot image: nodes are numbers */
static int fdt_check_header(const void *f) { return 0; }
static ulong fdt_totalsize(const void *f) { return 39803456; }
static int fdt_path_offset(const void *f, const char *p)
{
	return strstr(p, "/android") ? (strstr(p, "images") ? 20 : 2) : strstr(p, "images") ? 10 : strstr(p, "chosen") ? 3 : 1;
}
static int fdt_subnode_offset(const void *f, int n, const char *s) { return n + 1; }
static const void *fdt_getprop(const void *f, int n, const char *p, int *l)
{
	if (l) *l = 20;
	if (!strcmp(p, "value")) return n == 21 && getenv("BAD") ? "XXXXXXXXXXXXXXXXXXXX" : "SSSSSSSSSSSSSSSSSSSS";
	if (!strcmp(p, "bootargs")) return getenv("GIVEN");
	return n == 2 ? "4.19.325-cip131-st15-vanadium-gd1e92a05a1de" : "7.1.0-rc1-ztos-sdm845";
}
static int fit_image_get_data_and_size(const void *f, int n, const void **d, size_t *s) { *s = n == 20 ? 7600000 : 5640000; return 0; }
static void sha1_csum_wd(const void *d, unsigned n, u8 *o, unsigned c) { memset(o, 'S', 20); }
#include "letters.h"
#include "logo.h"
#include "body.c"
int main(int c, char **v)
{
	char *a[] = { "pickos", "5" };
	V = (struct video_priv){ calloc(1440 * 2960, 4), 5760, 1440, 2960, 5 };
	plan = v[1];
	do_pickos(0, 0, 2, a);
	printf("%s at %.1f s\n", os, now / 1000.0);
}
