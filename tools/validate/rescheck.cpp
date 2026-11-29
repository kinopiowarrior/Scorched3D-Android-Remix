// Validates a binary AndroidManifest.xml / resources.arsc / compiled XML with
// the platform's own parsers (frameworks/base/libs/androidfw, Android 9):
//   * ResXMLTree + ResTable  - the code path of Android 7.x/8.x devices
//   * LoadedArsc             - the AssetManager2 code path of Android 9+
// and shows which resource each device configuration resolves to.
//
// usage: rescheck <AndroidManifest.xml> <resources.arsc> [more compiled xml...]
#include <androidfw/LoadedArsc.h>
#include <androidfw/ResourceTypes.h>
#include <utils/String8.h>

#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>

using namespace android;

static int failures = 0;
#define FAIL(...) do { printf("FAIL: " __VA_ARGS__); printf("\n"); failures++; } while (0)

static std::vector<char> readFile(const char *p)
{
	std::vector<char> d;
	FILE *f = fopen(p, "rb");
	if (!f) { perror(p); exit(2); }
	char buf[65536];
	size_t n;
	while ((n = fread(buf, 1, sizeof(buf), f)) > 0) d.insert(d.end(), buf, buf + n);
	fclose(f);
	return d;
}

static std::string s16(const char16_t *s, size_t len)
{
	if (!s) return "(null)";
	return std::string(String8(s, len).string());
}

static std::string resolveOld(const ResTable &table, uint32_t id, const ResTable_config &cfg)
{
	Res_value v;
	uint32_t flags = 0;
	ResTable_config used;
	const_cast<ResTable &>(table).setParameters(&cfg);
	ssize_t block = table.getResource(id, &v, false, 0, &flags, &used);
	if (block < 0) return "<unresolved>";
	if (v.dataType == Res_value::TYPE_STRING) {
		size_t len;
		const char16_t *s = table.getTableStringBlock(block)->stringAt(v.data, &len);
		char buf[64];
		snprintf(buf, sizeof(buf), " [specflags 0x%x]", flags);
		return s16(s, len) + buf;
	}
	char buf[64];
	snprintf(buf, sizeof(buf), "type 0x%x data 0x%x", v.dataType, v.data);
	return buf;
}

static void dumpXml(const char *label, const std::vector<char> &d, const ResTable *table)
{
	ResXMLTree tree;
	status_t err = tree.setTo(d.data(), d.size(), true);
	if (err != NO_ERROR) { FAIL("%s: ResXMLTree::setTo -> %d", label, err); return; }
	printf("== %s (ResXMLTree OK)\n", label);
	ResXMLParser::event_code_t code;
	int depth = 0;
	ResTable_config cfg;
	memset(&cfg, 0, sizeof(cfg));
	cfg.density = 420;
	cfg.sdkVersion = 24;
	while ((code = tree.next()) != ResXMLParser::END_DOCUMENT && code != ResXMLParser::BAD_DOCUMENT) {
		if (code == ResXMLParser::START_TAG) {
			size_t len;
			const char16_t *name = tree.getElementName(&len);
			printf("%*s<%s", depth * 2, "", s16(name, len).c_str());
			uint32_t lastId = 0;
			for (size_t i = 0; i < tree.getAttributeCount(); i++) {
				uint32_t resId = tree.getAttributeNameResID(i);
				if (resId && resId < lastId) FAIL("attributes not sorted by resource id");
				if (resId) lastId = resId;
				const char16_t *an = tree.getAttributeName(i, &len);
				std::string aname = s16(an, len);
				size_t nslen = 0;
				const char16_t *ns = tree.getAttributeNamespace(i, &nslen);
				Res_value v;
				if (tree.getAttributeValue(i, &v) < 0) FAIL("getAttributeValue %zu", i);
				std::string val;
				char buf[64];
				switch (v.dataType) {
				case Res_value::TYPE_STRING: {
					const char16_t *sv = tree.getAttributeStringValue(i, &len);
					val = "\"" + s16(sv, len) + "\"";
					break;
				}
				case Res_value::TYPE_REFERENCE:
					snprintf(buf, sizeof(buf), "@0x%08x", v.data);
					val = buf;
					if (table && (v.data >> 24) == 0x7f) val += " -> " + resolveOld(*table, v.data, cfg);
					break;
				case Res_value::TYPE_INT_BOOLEAN: val = v.data ? "true" : "false"; break;
				case Res_value::TYPE_INT_HEX: snprintf(buf, sizeof(buf), "0x%x", v.data); val = buf; break;
				default: snprintf(buf, sizeof(buf), "%d (type 0x%x)", (int) v.data, v.dataType); val = buf;
				}
				printf(" %s%s[0x%08x]=%s", ns ? "android:" : "", aname.c_str(), resId, val.c_str());
			}
			printf(">\n");
			depth++;
		} else if (code == ResXMLParser::END_TAG) {
			depth--;
		}
	}
	if (code == ResXMLParser::BAD_DOCUMENT) FAIL("%s: BAD_DOCUMENT", label);
	if (depth != 0) FAIL("%s: unbalanced tags", label);
}

struct Dev { const char *name; int density; int sdk; };

static void checkLoadedArsc(const std::vector<char> &arsc)
{
	auto la = LoadedArsc::Load(StringPiece(arsc.data(), arsc.size()));
	if (!la) { FAIL("LoadedArsc::Load failed"); return; }
	printf("== LoadedArsc OK: %zu package(s)\n", la->GetPackages().size());
	const LoadedPackage *pkg = la->GetPackageById(0x7f);
	if (!pkg) { FAIL("no package 0x7f"); return; }
	printf("   package '%s' id 0x%02x\n", pkg->GetPackageName().c_str(), pkg->GetPackageId());
	uint32_t icon = pkg->FindEntryByName(u"mipmap", u"ic_launcher");
	uint32_t name = pkg->FindEntryByName(u"string", u"app_name");
	printf("   FindEntryByName: mipmap/ic_launcher=0x%08x string/app_name=0x%08x\n", icon, name);
	if (icon != 0x00010000 || name != 0x00020000) FAIL("unexpected resource ids");

	Dev devs[] = { {"Android 7.0 mdpi", 160, 24}, {"Android 7.1 420dpi", 420, 25}, {"Android 8.0 xxhdpi", 480, 26},
	               {"Android 13 560dpi", 560, 33}, {"Android 14 xhdpi", 320, 34}, {"Android 9 ldpi", 120, 28} };
	const char *names[] = { "ic_launcher", "ic_launcher_background", "ic_launcher_foreground", "ic_launcher_monochrome" };
	for (const Dev &d : devs) {
		ResTable_config dev;
		memset(&dev, 0, sizeof(dev));
		dev.density = d.density;
		dev.sdkVersion = d.sdk;
		printf("   %-20s", d.name);
		for (int type_idx = 0; type_idx < 2; type_idx++) {
			const TypeSpec *spec = pkg->GetTypeSpecByTypeIndex(type_idx);
			if (!spec) { FAIL("type index %d missing", type_idx); continue; }
			int entries = type_idx == 0 ? 4 : 1;
			for (int e = 0; e < entries; e++) {
				const ResTable_type *best = nullptr;
				ResTable_config bestCfg;
				memset(&bestCfg, 0, sizeof(bestCfg));
				for (size_t t = 0; t < spec->type_count; t++) {
					ResTable_config c;
					c.copyFromDtoH(spec->types[t]->config);
					if (!c.match(dev)) continue;
					if (LoadedPackage::GetEntryOffset(spec->types[t], e) == ResTable_type::NO_ENTRY) continue;
					if (best == nullptr || c.isBetterThan(bestCfg, &dev)) { best = spec->types[t]; bestCfg = c; }
				}
				if (!best) { FAIL("%s: nothing for type %d entry %d", d.name, type_idx, e); continue; }
				const ResTable_entry *ent = LoadedPackage::GetEntry(best, e);
				if (!ent) { FAIL("GetEntry"); continue; }
				const Res_value *v = reinterpret_cast<const Res_value *>(
					reinterpret_cast<const uint8_t *>(ent) + dtohs(ent->size));
				size_t len = 0;
				const char16_t *s = la->GetStringPool()->stringAt(v->data, &len);
				if (type_idx == 0 && e == 0) printf(" icon=%s", s16(s, len).c_str());
				if (type_idx == 1) printf(" label='%s'", s16(s, len).c_str());
				if (type_idx == 0 && e == 0) {
					bool xml = s16(s, len).find(".xml") != std::string::npos;
					if (xml != (d.sdk >= 26)) FAIL("%s picked the wrong icon kind", d.name);
				}
				(void) names;
			}
		}
		printf("\n");
	}
}

int main(int argc, char **argv)
{
	if (argc < 3) { fprintf(stderr, "usage: %s AndroidManifest.xml resources.arsc [xml...]\n", argv[0]); return 2; }
	std::vector<char> man = readFile(argv[1]);
	std::vector<char> arsc = readFile(argv[2]);

	ResTable table;
	status_t err = table.add(arsc.data(), arsc.size());
	if (err != NO_ERROR) FAIL("ResTable::add -> %d", err);
	else printf("== ResTable::add OK, %zu package(s)\n", table.getBasePackageCount());

	dumpXml(argv[1], man, err == NO_ERROR ? &table : nullptr);
	for (int i = 3; i < argc; i++) {
		std::vector<char> x = readFile(argv[i]);
		dumpXml(argv[i], x, err == NO_ERROR ? &table : nullptr);
	}

	// Old-style lookups for a range of devices
	if (err == NO_ERROR) {
		Dev devs[] = { {"7.0 mdpi", 160, 24}, {"7.1 420dpi", 420, 25}, {"8.0 xxhdpi", 480, 26}, {"14 xhdpi", 320, 34} };
		for (const Dev &d : devs) {
			ResTable_config c;
			memset(&c, 0, sizeof(c));
			c.density = d.density;
			c.sdkVersion = d.sdk;
			printf("   ResTable %-12s icon=%s label=%s\n", d.name, resolveOld(table, 0x7f010000, c).c_str(),
			       resolveOld(table, 0x7f020000, c).c_str());
		}
	}
	checkLoadedArsc(arsc);
	printf(failures ? "RESULT: %d failure(s)\n" : "RESULT: OK\n", failures);
	return failures ? 1 : 0;
}
