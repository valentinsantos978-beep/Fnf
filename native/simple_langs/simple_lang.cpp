/**************************************************************************/
/*  simple_lang.cpp                                                       */
/**************************************************************************/

#include "simple_lang.h"

#include "core/object/class_db.h"

static void _sl_add(Dictionary &p_table, const char *p_phrase, const char *p_canonical) {
	p_table[String(p_phrase)] = String(p_canonical);
}

// Forma compacta para as tabelas didaticas novos: "frase=canonico;frase=canonico".
static void _sl_add_list(Dictionary &p_table, const char *p_data) {
	for (String item : String(p_data).split(";")) {
		if (item.is_empty()) {
			continue;
		}
		PackedStringArray pair = item.split("=");
		if (pair.size() == 2) {
			p_table[pair[0]] = pair[1];
		}
	}
}

Dictionary SimpleLang::_get_dialect(const String &p_dialect) {
	Dictionary d;
	Dictionary events;
	Dictionary keywords;
	Dictionary commands;
	Dictionary funcs;

	// C, C++ e Lua sao catalogados como dialetos didacticos. O tradutor GDScript
	// faz a traducao para EasyScript; este modulo nao e um compilador nativo.
	if (p_dialect == "c" || p_dialect == "cpp" || p_dialect == "lua") {
		d = _get_dialect("en");
		if (p_dialect == "c") {
			d["name"] = "C didactico";
			d["extension"] = "c";
		} else if (p_dialect == "cpp") {
			d["name"] = "C++ didactico";
			d["extension"] = "cpp";
		} else {
			d["name"] = "Lua didactico";
			d["extension"] = "lua";
		}
		return d;
	}

	if (p_dialect == "pt") {
		d["name"] = "Portugol Game";
		d["extension"] = "pgf";

		_sl_add(events, "ao iniciar", "on_start");
		_sl_add(events, "a cada frame", "on_frame");
		_sl_add(events, "ao apertar", "on_key");
		_sl_add(events, "ao soltar", "on_key_up");
		_sl_add(events, "ao colidir", "on_collide");
		_sl_add(events, "ao tempo", "on_timer");
		_sl_add(events, "a cada", "every");

		_sl_add(keywords, "se", "if");
		_sl_add(keywords, "senao se", "elif");
		_sl_add(keywords, "senao", "else");
		_sl_add(keywords, "enquanto", "while");
		_sl_add(keywords, "repita", "repeat");
		_sl_add(keywords, "para cada", "for");
		_sl_add(keywords, "em", "in");
		_sl_add(keywords, "pare", "break");
		_sl_add(keywords, "continue", "continue");
		_sl_add(keywords, "continuar", "continue");
		_sl_add(keywords, "retorne", "return");
		_sl_add(keywords, "retornar", "return");
		_sl_add(keywords, "definir", "define");
		_sl_add(keywords, "funcao", "func");
		_sl_add(keywords, "função", "func");
		_sl_add(keywords, "verdadeiro", "true");
		_sl_add(keywords, "falso", "false");
		_sl_add(keywords, "nulo", "null");
		_sl_add(keywords, "e", "and");
		_sl_add(keywords, "ou", "or");
		_sl_add(keywords, "nao", "not");
		_sl_add(keywords, "não", "not");

		_sl_add(commands, "dizer", "say");
		_sl_add(commands, "falar", "say");
		_sl_add(commands, "esperar", "wait");
		_sl_add(commands, "aguardar", "wait");
		_sl_add(commands, "mover", "move");
		_sl_add(commands, "ir para", "go_to");
		_sl_add(commands, "girar", "rotate");
		_sl_add(commands, "escalar", "scale");
		_sl_add(commands, "mostrar", "show");
		_sl_add(commands, "esconder", "hide");
		_sl_add(commands, "mudar texto", "set_text");
		_sl_add(commands, "mudar cor", "set_color");
		_sl_add(commands, "mudar animacao", "set_animation");
		_sl_add(commands, "mudar animação", "set_animation");
		_sl_add(commands, "tocar som", "play_sound");
		_sl_add(commands, "parar som", "stop_sound");
		_sl_add(commands, "criar", "spawn");
		_sl_add(commands, "destruir", "destroy");
		_sl_add(commands, "chamar", "call");
		_sl_add(commands, "emitir", "emit");
		_sl_add(commands, "batida", "beat");
		_sl_add(commands, "pulso", "beat");
		_sl_add(commands, "tremer", "shake");
		_sl_add(commands, "faisca", "flash");
		_sl_add(commands, "faísca", "flash");
		_sl_add(commands, "dancar", "dance");
		_sl_add(commands, "dançar", "dance");
		_sl_add(commands, "olhar para", "look_at");
		_sl_add(commands, "empurrar", "push");
		_sl_add(commands, "definir velocidade", "set_velocity");

		_sl_add(funcs, "tecla", "key");
		_sl_add(funcs, "mouse_x", "mouse_x");
		_sl_add(funcs, "mouse_y", "mouse_y");
		_sl_add(funcs, "abs", "abs");
		_sl_add(funcs, "min", "min");
		_sl_add(funcs, "max", "max");
		_sl_add(funcs, "arredonda", "round");
		_sl_add(funcs, "aleatorio", "random");
		_sl_add(funcs, "aleatório", "random");
		_sl_add(funcs, "comprimento", "length");
		_sl_add(funcs, "tempo", "time");
		_sl_add(funcs, "numero", "num");
		_sl_add(funcs, "número", "num");
		_sl_add(funcs, "texto", "str");
	} else if (p_dialect == "en") {
		d["name"] = "EasyScript";
		d["extension"] = "es";

		_sl_add(events, "on start", "on_start");
		_sl_add(events, "every frame", "on_frame");
		_sl_add(events, "on key", "on_key");
		_sl_add(events, "on key up", "on_key_up");
		_sl_add(events, "on collide", "on_collide");
		_sl_add(events, "on timer", "on_timer");
		_sl_add(events, "every", "every");

		_sl_add(keywords, "if", "if");
		_sl_add(keywords, "else if", "elif");
		_sl_add(keywords, "elif", "elif");
		_sl_add(keywords, "else", "else");
		_sl_add(keywords, "while", "while");
		_sl_add(keywords, "repeat", "repeat");
		_sl_add(keywords, "for", "for");
		_sl_add(keywords, "in", "in");
		_sl_add(keywords, "break", "break");
		_sl_add(keywords, "continue", "continue");
		_sl_add(keywords, "return", "return");
		_sl_add(keywords, "set", "define");
		_sl_add(keywords, "let", "define");
		_sl_add(keywords, "function", "func");
		_sl_add(keywords, "func", "func");
		_sl_add(keywords, "true", "true");
		_sl_add(keywords, "false", "false");
		_sl_add(keywords, "null", "null");
		_sl_add(keywords, "and", "and");
		_sl_add(keywords, "or", "or");
		_sl_add(keywords, "not", "not");

		_sl_add(commands, "say", "say");
		_sl_add(commands, "print", "say");
		_sl_add(commands, "wait", "wait");
		_sl_add(commands, "move", "move");
		_sl_add(commands, "go to", "go_to");
		_sl_add(commands, "rotate", "rotate");
		_sl_add(commands, "scale", "scale");
		_sl_add(commands, "show", "show");
		_sl_add(commands, "hide", "hide");
		_sl_add(commands, "set text", "set_text");
		_sl_add(commands, "set color", "set_color");
		_sl_add(commands, "set animation", "set_animation");
		_sl_add(commands, "play sound", "play_sound");
		_sl_add(commands, "stop sound", "stop_sound");
		_sl_add(commands, "spawn", "spawn");
		_sl_add(commands, "destroy", "destroy");
		_sl_add(commands, "call", "call");
		_sl_add(commands, "emit", "emit");
		_sl_add(commands, "beat", "beat");
		_sl_add(commands, "shake", "shake");
		_sl_add(commands, "flash", "flash");
		_sl_add(commands, "dance", "dance");
		_sl_add(commands, "look at", "look_at");
		_sl_add(commands, "push", "push");
		_sl_add(commands, "set velocity", "set_velocity");

		_sl_add(funcs, "key", "key");
		_sl_add(funcs, "mouse_x", "mouse_x");
		_sl_add(funcs, "mouse_y", "mouse_y");
		_sl_add(funcs, "abs", "abs");
		_sl_add(funcs, "min", "min");
		_sl_add(funcs, "max", "max");
		_sl_add(funcs, "round", "round");
		_sl_add(funcs, "random", "random");
		_sl_add(funcs, "length", "length");
		_sl_add(funcs, "time", "time");
		_sl_add(funcs, "num", "num");
		_sl_add(funcs, "str", "str");
	} else if (p_dialect == "py") {
		d["name"] = "MiniPython";
		d["extension"] = "mip";
		_sl_add_list(events, "on_start=on_start;on frame=on_frame;on_frame=on_frame;on key=on_key;on_key=on_key;on key up=on_key_up;on_key_up=on_key_up;on collide=on_collide;on_collide=on_collide;on timer=on_timer;on_timer=on_timer;every=every");
		_sl_add_list(keywords, "if=if;elif=elif;else=else;while=while;for=for;in=in;break=break;continue=continue;return=return;def=func;true=true;false=false;none=null;and=and;or=or;not=not");
		_sl_add_list(commands, "print=say;say=say;wait=wait;sleep=wait;move=move;go to=go_to;go_to=go_to;rotate=rotate;scale=scale;show=show;hide=hide;set text=set_text;set_text=set_text;set color=set_color;set_color=set_color;set animation=set_animation;set_animation=set_animation;play sound=play_sound;play_sound=play_sound;stop sound=stop_sound;stop_sound=stop_sound;spawn=spawn;destroy=destroy;call=call;emit=emit;beat=beat;shake=shake;flash=flash;dance=dance;look at=look_at;look_at=look_at;push=push;set velocity=set_velocity;set_velocity=set_velocity");
		_sl_add_list(funcs, "key=key;mouse_x=mouse_x;mouse_y=mouse_y;abs=abs;min=min;max=max;round=round;random=random;range=range;len=length;length=length;time=time;int=int;float=float;num=num;str=str");
	} else {
		d["name"] = "MiniJavaScript";
		d["extension"] = "mjs";
		_sl_add_list(events, "on_start=on_start;on frame=on_frame;on_frame=on_frame;on key=on_key;on_key=on_key;on key up=on_key_up;on_key_up=on_key_up;on collide=on_collide;on_collide=on_collide;on timer=on_timer;on_timer=on_timer;every=every");
		_sl_add_list(keywords, "if=if;else if=elif;elif=elif;else=else;while=while;for=for;in=in;of=in;break=break;continue=continue;return=return;let=define;const=define;var=define;function=func;func=func;true=true;false=false;null=null;and=and;or=or;not=not");
		_sl_add_list(commands, "print=say;say=say;wait=wait;move=move;go to=go_to;go_to=go_to;rotate=rotate;scale=scale;show=show;hide=hide;set text=set_text;set_text=set_text;set color=set_color;set_color=set_color;set animation=set_animation;set_animation=set_animation;play sound=play_sound;play_sound=play_sound;stop sound=stop_sound;stop_sound=stop_sound;spawn=spawn;destroy=destroy;call=call;emit=emit;beat=beat;shake=shake;flash=flash;dance=dance;look at=look_at;look_at=look_at;push=push;set velocity=set_velocity;set_velocity=set_velocity");
		_sl_add_list(funcs, "key=key;mouse_x=mouse_x;mouse_y=mouse_y;abs=abs;min=min;max=max;round=round;random=random;range=range;len=length;length=length;time=time;int=int;float=float;num=num;number=num;str=str;string=str");
	}

	d["events"] = events;
	d["keywords"] = keywords;
	d["commands"] = commands;
	d["funcs"] = funcs;
	return d;
}

String SimpleLang::_canonical(const Dictionary &p_table, const String &p_phrase) {
	const String wanted = p_phrase.to_lower();
	Array keys = p_table.keys();
	for (int i = 0; i < keys.size(); i++) {
		String phrase = keys[i];
		if (phrase.to_lower() == wanted) {
			String value = p_table[keys[i]];
			return value;
		}
	}
	return "";
}

PackedStringArray SimpleLang::get_dialect_ids() {
	PackedStringArray ids;
	ids.push_back("pt");
	ids.push_back("en");
	ids.push_back("py");
	ids.push_back("js");
	ids.push_back("c");
	ids.push_back("cpp");
	ids.push_back("lua");
	return ids;
}

String SimpleLang::get_dialect_name(const String &p_dialect) {
	Dictionary d = _get_dialect(p_dialect);
	String value = d["name"];
	return value;
}

String SimpleLang::get_dialect_extension(const String &p_dialect) {
	Dictionary d = _get_dialect(p_dialect);
	String value = d["extension"];
	return value;
}

String SimpleLang::detect_dialect(const String &p_path) {
	const String extension = p_path.get_extension().to_lower();
	if (extension == "pgf") {
		return "pt";
	}
	if (extension == "es") {
		return "en";
	}
	if (extension == "mip") {
		return "py";
	}
	if (extension == "mjs") {
		return "js";
	}
	if (extension == "c") {
		return "c";
	}
	if (extension == "cpp" || extension == "cc" || extension == "cxx") {
		return "cpp";
	}
	if (extension == "lua") {
		return "lua";
	}
	return "";
}

Dictionary SimpleLang::get_events(const String &p_dialect) {
	Dictionary d = _get_dialect(p_dialect);
	Dictionary value = d["events"];
	return value;
}

Dictionary SimpleLang::get_keywords(const String &p_dialect) {
	Dictionary d = _get_dialect(p_dialect);
	Dictionary value = d["keywords"];
	return value;
}

Dictionary SimpleLang::get_commands(const String &p_dialect) {
	Dictionary d = _get_dialect(p_dialect);
	Dictionary value = d["commands"];
	return value;
}

Dictionary SimpleLang::get_functions(const String &p_dialect) {
	Dictionary d = _get_dialect(p_dialect);
	Dictionary value = d["funcs"];
	return value;
}

String SimpleLang::canonical_event(const String &p_dialect, const String &p_phrase) {
	Dictionary d = _get_dialect(p_dialect);
	Dictionary table = d["events"];
	return _canonical(table, p_phrase);
}

String SimpleLang::canonical_keyword(const String &p_dialect, const String &p_phrase) {
	Dictionary d = _get_dialect(p_dialect);
	Dictionary table = d["keywords"];
	return _canonical(table, p_phrase);
}

String SimpleLang::canonical_command(const String &p_dialect, const String &p_phrase) {
	Dictionary d = _get_dialect(p_dialect);
	Dictionary table = d["commands"];
	return _canonical(table, p_phrase);
}

String SimpleLang::canonical_function(const String &p_dialect, const String &p_phrase) {
	Dictionary d = _get_dialect(p_dialect);
	Dictionary table = d["funcs"];
	return _canonical(table, p_phrase);
}

void SimpleLang::_bind_methods() {
	ClassDB::bind_static_method("SimpleLang", D_METHOD("get_dialect_ids"), &SimpleLang::get_dialect_ids);
	ClassDB::bind_static_method("SimpleLang", D_METHOD("get_dialect_name", "dialect"), &SimpleLang::get_dialect_name);
	ClassDB::bind_static_method("SimpleLang", D_METHOD("get_dialect_extension", "dialect"), &SimpleLang::get_dialect_extension);
	ClassDB::bind_static_method("SimpleLang", D_METHOD("detect_dialect", "path"), &SimpleLang::detect_dialect);
	ClassDB::bind_static_method("SimpleLang", D_METHOD("get_events", "dialect"), &SimpleLang::get_events);
	ClassDB::bind_static_method("SimpleLang", D_METHOD("get_keywords", "dialect"), &SimpleLang::get_keywords);
	ClassDB::bind_static_method("SimpleLang", D_METHOD("get_commands", "dialect"), &SimpleLang::get_commands);
	ClassDB::bind_static_method("SimpleLang", D_METHOD("get_functions", "dialect"), &SimpleLang::get_functions);
	ClassDB::bind_static_method("SimpleLang", D_METHOD("canonical_event", "dialect", "phrase"), &SimpleLang::canonical_event);
	ClassDB::bind_static_method("SimpleLang", D_METHOD("canonical_keyword", "dialect", "phrase"), &SimpleLang::canonical_keyword);
	ClassDB::bind_static_method("SimpleLang", D_METHOD("canonical_command", "dialect", "phrase"), &SimpleLang::canonical_command);
	ClassDB::bind_static_method("SimpleLang", D_METHOD("canonical_function", "dialect", "phrase"), &SimpleLang::canonical_function);
}
