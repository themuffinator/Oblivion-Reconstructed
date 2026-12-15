import re
from pathlib import Path
import unittest


REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src" / "game"


def extract_function_block(source: str, function_name: str) -> str:
	pattern = re.compile(rf"\b{re.escape(function_name)}\s*\([^)]*\)\s*\{{", re.MULTILINE)
	match = pattern.search(source)
	if not match:
		raise AssertionError(f"Function {function_name} not found")
	start = match.end()
	depth = 1
	idx = start
	while idx < len(source) and depth > 0:
		char = source[idx]
		if char == "{":
			depth += 1
		elif char == "}":
			depth -= 1
		idx += 1
	return source[match.start():idx]


class RetailParityFixesRegressionTest(unittest.TestCase):
	def test_deatomizer_homing_and_impact_match_retail(self) -> None:
		monster_src = (SRC / "g_monster.c").read_text(encoding="utf-8")
		think = extract_function_block(monster_src, "deatom_think")
		touch = extract_function_block(monster_src, "deatom_touch")
		fire = extract_function_block(monster_src, "fire_deatom")

		self.assertIn("!self->enemy->inuse", think)
		self.assertNotIn("deatom_target_ent", think)
		self.assertNotIn("deatom_target_ent", fire)
		self.assertIn("deatom->enemy = best_ent;", fire)
		self.assertIn("roll = self->s.angles[ROLL];", think)
		self.assertIn("self->s.angles[ROLL] = roll;", think)
		self.assertIn("TE_FLECHETTE", touch)
		self.assertNotIn("TE_BLUEHYPERBLASTER", touch)
		self.assertIn("ent->takedamage != DAMAGE_AIM", fire)

	def test_plasma_bolt_renderfx_and_mine_detpack_fixes(self) -> None:
		weapon_src = (SRC / "g_weapon.c").read_text(encoding="utf-8")
		plasma = extract_function_block(weapon_src, "fire_plasma_bolt")
		mine = extract_function_block(weapon_src, "fire_proximity_mine")
		detpack = extract_function_block(weapon_src, "detpack_touch")

		self.assertIn("RF_SHELL_RED | RF_SHELL_GREEN | RF_SHELL_BLUE", plasma)
		self.assertNotIn("RF_WEAPONMODEL", plasma)
		self.assertIn("mine->nextthink = 0;", mine)
		self.assertIn("mine->clipmask = MASK_PLAYERSOLID;", mine)
		self.assertIn("crandom() * 10.0f", mine)
		self.assertIn("self->enemy", detpack)

	def test_give_rifle_plasma_and_client_obituary_and_view_fixes(self) -> None:
		cmds_src = (SRC / "g_cmds.c").read_text(encoding="utf-8")
		client_src = (SRC / "p_client.c").read_text(encoding="utf-8")
		view_src = (SRC / "p_view.c").read_text(encoding="utf-8")
		pweapon_src = (SRC / "p_weapon.c").read_text(encoding="utf-8")

		give = extract_function_block(cmds_src, "Cmd_Give_f")
		self.assertIn('"Rifle Plasma"', give)

		obituary = extract_function_block(client_src, "ClientObituary")
		self.assertIn("case MOD_MINE_SPLASH:", obituary)
		self.assertIn('"has a short memory"', obituary)

		toss = extract_function_block(client_src, "TossClientWeapon")
		self.assertIn('"Blaster"', toss)
		self.assertIn('"Plasma Pistol"', toss)

		pdie = extract_function_block(client_src, "player_die")
		self.assertIn("meansOfDeath == MOD_DEATOMIZER", pdie)
		self.assertIn("MZ_LOGOUT | MZ_SILENCED", pdie)
		self.assertIn("ThrowClientHead (self, damage);", pdie)

		blend = extract_function_block(view_src, "SV_CalcBlend")
		self.assertIn("ent->client->remote_view_active && ent->client->remote_view_entity", blend)

		change = extract_function_block(pweapon_src, "ChangeWeapon")
		self.assertIn("remote_view_saved_gunindex", change)

	def test_disintegration_covers_all_20_non_bosses_and_exempts_bosses(self) -> None:
		non_bosses = [
			("m_actor.c", "actor_die"),
			("m_berserk.c", "berserk_die"),
			("m_brain.c", "brain_die"),
			("m_chick.c", "chick_die"),
			("m_cyborg.c", "cyborg_die"),
			("m_flipper.c", "flipper_die"),
			("m_float.c", "floater_die"),
			("m_flyer.c", "flyer_die"),
			("m_gladiator.c", "gladiator_die"),
			("m_gunner.c", "gunner_die"),
			("m_hover.c", "hover_die"),
			("m_infantry.c", "infantry_die"),
			("m_insane.c", "insane_die"),
			("m_kigrax.c", "kigrax_die"),
			("m_medic.c", "medic_die"),
			("m_mutant.c", "mutant_die"),
			("m_parasite.c", "parasite_die"),
			("m_soldier.c", "soldier_die"),
			("m_spider.c", "spider_die"),
			("m_tank.c", "tank_die"),
		]
		for filename, fn in non_bosses:
			with self.subTest(file=filename, fn=fn):
				src = (SRC / filename).read_text(encoding="utf-8")
				block = extract_function_block(src, fn)
				self.assertIn("MOD_DEATOMIZER", block)
				self.assertIn("BecomeDisintegration", block)

		bosses = [
			("m_badass.c", "badass_die"),
			("m_boss2.c", "boss2_die"),
			("m_boss31.c", "jorg_die"),
			("m_boss32.c", "makron_die"),
			("m_supertank.c", "supertank_die"),
		]
		for filename, fn in bosses:
			with self.subTest(boss=filename, fn=fn):
				src = (SRC / filename).read_text(encoding="utf-8")
				block = extract_function_block(src, fn)
				self.assertNotIn("BecomeDisintegration", block)
				self.assertNotIn("MOD_DEATOMIZER", block)

	def test_corpse_spawn_removed_from_monster_start_and_monsters_fixed(self) -> None:
		monster_src = (SRC / "g_monster.c").read_text(encoding="utf-8")
		self.assertNotIn("Monster_SpawnCorpse", monster_src)
		self.assertIn('"monster_flyer"', extract_function_block(monster_src, "flymonster_start_go"))

		actor_run = extract_function_block((SRC / "m_actor.c").read_text(encoding="utf-8"), "actor_run")
		self.assertIn("(level.time < self->pain_debounce_time) && !self->enemy", actor_run)

		badass_src = (SRC / "m_badass.c").read_text(encoding="utf-8")
		self.assertIn("self->s.frame == 4", extract_function_block(badass_src, "badass_gib_think"))
		self.assertIn("MOVETYPE_TOSS", extract_function_block(badass_src, "badass_die_gibs"))
		self.assertIn("MZ2_TANK_ROCKET_1", extract_function_block(badass_src, "badass_rocket_right"))
		self.assertIn("MZ2_TANK_ROCKET_1", extract_function_block(badass_src, "badass_rocket_left"))

		spider_hit = extract_function_block((SRC / "m_spider.c").read_text(encoding="utf-8"), "spider_melee_hit")
		self.assertIn("CHAN_AUTO", spider_hit)
		self.assertNotIn("CHAN_WEAPON", spider_hit)

	def test_entities_triggers_movers_screenfader_fixes(self) -> None:
		trigger_src = (SRC / "g_trigger.c").read_text(encoding="utf-8")
		self.assertIn("PUSH_START_OFF", extract_function_block(trigger_src, "SP_trigger_push"))
		self.assertIn("trigger_push_use", extract_function_block(trigger_src, "SP_trigger_push"))

		rtrain_src = (SRC / "g_rtrain.c").read_text(encoding="utf-8")
		self.assertIn("if (ent->speed > 0.0f)", extract_function_block(rtrain_src, "rotate_train_find"))

		func_src = (SRC / "g_func.c").read_text(encoding="utf-8")
		self.assertIn("#define ROTATING_LOOP 32", func_src)
		rot_use = extract_function_block(func_src, "rotating_use")
		self.assertIn("if (self->decel > 0.0f)", rot_use)
		self.assertGreaterEqual(rot_use.count("self->touch = rotating_touch;"), 2)
		self.assertIn("self->use = NULL;", rot_use)
		self.assertNotIn("G_UseTargets", rot_use)
		self.assertNotIn("G_UseTargets", extract_function_block(func_src, "rotating_done"))
		self.assertNotIn("G_UseTargets", extract_function_block(func_src, "rotating_decel"))
		self.assertIn("if (self->wait == -1)", extract_function_block(func_src, "SP_func_water"))
		self.assertIn("self->spawnflags |= DOOR_TOGGLE;", extract_function_block(func_src, "SP_func_water"))
		self.assertIn("self->wait = (float)(self->dmg * self->count + 40);", extract_function_block(func_src, "SP_func_train"))

		misc_src = (SRC / "g_misc.c").read_text(encoding="utf-8")
		self.assertIn('strncmp (other->classname, "misc_camera", 11)', extract_function_block(misc_src, "path_corner_touch"))
		self.assertNotIn("self->wait = 1.0f;", extract_function_block(misc_src, "SP_misc_screenfader"))
		self.assertIn("G_ScreenFade_RebuildActive", (SRC / "g_save.c").read_text(encoding="utf-8"))

		target_src = (SRC / "g_target.c").read_text(encoding="utf-8")
		self.assertIn("self->owner = &g_edicts[0];", extract_function_block(target_src, "target_laser_think"))

	def test_round2_retail_parity_fixes(self) -> None:
		weapon_src = (SRC / "g_weapon.c").read_text(encoding="utf-8")
		self.assertIn("tr.ent->solid == SOLID_BBOX", extract_function_block(weapon_src, "fire_rail"))
		oblit_fire = extract_function_block(weapon_src, "fire_obliterator_projectile")
		self.assertIn("EF_GRENADE", oblit_fire)
		self.assertNotIn("EF_ROCKET", oblit_fire)
		mine_exp = extract_function_block(weapon_src, "proximity_mine_explode")
		self.assertIn("MULTICAST_PVS", mine_exp)
		self.assertNotIn("MULTICAST_PHS", mine_exp)

		rtdu_src = (SRC / "g_rtdu.c").read_text(encoding="utf-8")
		self.assertIn("gi.multicast(self->s.origin, MULTICAST_PVS);", extract_function_block(rtdu_src, "RTDU_TurretAttack"))

		items_src = (SRC / "g_items.c").read_text(encoding="utf-8")
		self.assertIn('FindItem("blaster")', extract_function_block(items_src, "Pickup_Ammo"))
		itemlist_pos = [
			items_src.index('"ammo_mines"'),
			items_src.index('"ammo_detpack"'),
			items_src.index('"ammo_dod"'),
			items_src.index('"weapon_dod"'),
			items_src.index('"weapon_grenadelauncher"'),
			items_src.index('"weapon_deatomizer"'),
			items_src.index('"weapon_plasma_rifle"'),
			items_src.index('"weapon_remote_detonator"'),
			items_src.index('"weapon_rtdu"'),
			items_src.index('"ammo_pistolplasma"'),
			items_src.index('"ammo_rifleplasma"'),
			items_src.index('"ammo_shells"'),
		]
		self.assertEqual(itemlist_pos, sorted(itemlist_pos))

		hud_src = (SRC / "p_hud.c").read_text(encoding="utf-8")
		help_block = extract_function_block(hud_src, "HelpComputer")
		self.assertIn("game.helpmessage1", help_block)
		self.assertIn("game.helpmessage2", help_block)

		actor_spawn = extract_function_block((SRC / "m_actor.c").read_text(encoding="utf-8"), "SP_misc_actor")
		corpse_section = actor_spawn.split("if (self->spawnflags & ACTOR_SPAWNFLAG_CORPSE)")[1].split("return;")[0]
		self.assertNotIn("takedamage", corpse_section)

		flash_src = (SRC / "m_flash.c").read_text(encoding="utf-8")
		self.assertIn("30.0, -18.0, 3.0,", flash_src)
		self.assertIn("30.0, 18.0, 3.0,", flash_src)

		ai_src = (SRC / "g_ai.c").read_text(encoding="utf-8")
		self.assertIn("if (dist > 100.0f)", extract_function_block(ai_src, "Actor_FindFollowTarget"))
		self.assertIn("AttackFinished (self, random());", extract_function_block(ai_src, "HuntTarget"))

		misc_src = (SRC / "g_misc.c").read_text(encoding="utf-8")
		exp_block = extract_function_block(misc_src, "func_explosive_explode")
		self.assertIn("radius = self->wait;", exp_block)
		self.assertNotIn("self->dmg_radius", exp_block)
		exp_spawn = extract_function_block(misc_src, "SP_func_explosive")
		self.assertIn("self->wait = (float)(self->dmg * self->count + 40);", exp_spawn)
		dest_spawn = extract_function_block(misc_src, "SP_info_teleport_dest")
		self.assertIn("VectorSet (self->mins, -32, -32, -24);", dest_spawn)
		self.assertIn("VectorSet (self->maxs, 32, 32, 16);", dest_spawn)

		trig_src = (SRC / "g_trigger.c").read_text(encoding="utf-8")
		tp_touch = extract_function_block(trig_src, "trigger_teleport_touch")
		self.assertIn("G_Find(NULL, FOFS(targetname), self->target);", tp_touch)
		self.assertNotIn("touch_debounce_time", tp_touch)

		save_src = (SRC / "g_save.c").read_text(encoding="utf-8")
		self.assertIn('{"mangle", FOFS(mangle), F_VECTOR},', save_src)
		self.assertIn('{"mangle_vec", FOFS(mangle), F_VECTOR},', save_src)

		cam_src = (SRC / "g_camera.c").read_text(encoding="utf-8")
		self.assertIn("CAMERA_MAX_STEPS_PER_THINK", cam_src)
		self.assertIn("if (next == self->movetarget)", extract_function_block(cam_src, "Camera_MoveStep"))


if __name__ == "__main__":
	unittest.main()
