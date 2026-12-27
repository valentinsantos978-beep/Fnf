/**************************************************************************/
/*  simple_lang.h                                                         */
/**************************************************************************/
/* SimpleLangs: catalogo nativo das quatro linguagens didaticas. */
/**************************************************************************/

#pragma once

#include "core/object/ref_counted.h"
#include "core/variant/variant.h"

class SimpleLang : public RefCounted {
	GDCLASS(SimpleLang, RefCounted);

protected:
	static void _bind_methods();

private:
	static Dictionary _get_dialect(const String &p_dialect);
	static String _canonical(const Dictionary &p_table, const String &p_phrase);

public:
	static PackedStringArray get_dialect_ids();
	static String get_dialect_name(const String &p_dialect);
	static String get_dialect_extension(const String &p_dialect);
	static String detect_dialect(const String &p_path);

	static Dictionary get_events(const String &p_dialect);
	static Dictionary get_keywords(const String &p_dialect);
	static Dictionary get_commands(const String &p_dialect);
	static Dictionary get_functions(const String &p_dialect);

	static String canonical_event(const String &p_dialect, const String &p_phrase);
	static String canonical_keyword(const String &p_dialect, const String &p_phrase);
	static String canonical_command(const String &p_dialect, const String &p_phrase);
	static String canonical_function(const String &p_dialect, const String &p_phrase);
};
