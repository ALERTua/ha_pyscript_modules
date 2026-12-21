# https://github.com/custom-components/pyscript
from imports import *
from entities.switch import Switch

# The last volume of each speaker, one attribute for each entity id. A speaker that is
# off reports no volume, so turn_on reads the level here. It survives a reload and a restart.
KNOWN_VOLUMES = 'pyscript.media_player_volumes'
state.persist(KNOWN_VOLUMES, default_value='')


class MediaPlayer(Switch):
    def wait_idle(self, state_check_now=True, state_hold=2.0, timeout=None):
        return tools.wait_speaker_idle(
            self.entity_id,
            state_check_now=state_check_now,
            state_hold=state_hold,
            timeout=timeout,
        )

    def volume_set(self, volume_level: float):  # 1.0
        return media_player.volume_set(
            entity_id=self.entity_id, volume_level=volume_level
        )

    def volume_up(self):
        return media_player.volume_up(entity_id=self.entity_id)

    def volume_down(self):
        return media_player.volume_down(entity_id=self.entity_id)

    # The speakers that a task turns on now.
    turning_on = set()

    def volume(self):
        # 0.0 is a valid volume; `or None` turned it into None
        volume = self.state(attr='volume_level', default=None)
        if volume is not None and volume != self._known_volume():
            entity(KNOWN_VOLUMES).setattr(self.entity_id, volume)
        return volume

    def _known_volume(self):
        return (state.getattr(KNOWN_VOLUMES) or {}).get(self.entity_id)

    def turn_off(self, **kwargs):
        # Remember the volume: after the start, turn_on sets it again.
        self.volume()
        return super().turn_off(**kwargs)

    def volume_limit(self, lower=0.0, upper=1.0):
        current_volume = self.volume()
        if current_volume is None:
            return

        if current_volume < lower:
            self.volume_set(lower)
        elif current_volume > upper:
            self.volume_set(upper)

    def turn_on(self):
        # A Google speaker plays a long start sound when it turns on. A volume change
        # right after the start stops that sound, so the calls go without pauses.
        if self.is_not_off():
            return

        if self.state('mass_player_type') == 'group':
            # The group starts its members. Start each of them with the volume change first.
            MediaPlayer.turn_on_many(self.state('group_members') or [])
            media_player.turn_on(entity_id=self.entity_id, blocking=True)
            return

        if self.entity_id in MediaPlayer.turning_on:
            # Another task changes the volume of this speaker now. Wait for it,
            # so that this task does not read the volume in the middle of the change.
            for _ in range(40):  # at most 10 s
                if self.entity_id not in MediaPlayer.turning_on:
                    break
                task.sleep(0.25)
            return

        MediaPlayer.turning_on.add(self.entity_id)
        try:
            self._turn_on_quietly()
        finally:
            MediaPlayer.turning_on.discard(self.entity_id)

    def _turn_on_quietly(self):
        wanted = self._known_volume()
        if wanted is None:
            # No known level to set back: a plain start. The volume that the speaker
            # then reports goes into the store for the next start.
            media_player.turn_on(entity_id=self.entity_id, blocking=True)
            if self._wait_volume() is None:
                log.warning(f"{__name__}: {self.entity_id}: reports no volume")
            return

        # The lowest volume at the same moment as the start keeps the start sound of a
        # Google speaker almost silent. Volume 0 works as mute on a Google speaker, and
        # Music Assistant drops the fraction of volume * 100, so 0.01 is its lowest level
        # above 0. When the start is done, the old level goes back at once.
        media_player.turn_on(entity_id=self.entity_id)
        media_player.volume_set(
            entity_id=self.entity_id, volume_level=0.01, blocking=True
        )
        self.wait_for('idle', 'playing', 'paused', 'on', timeout=10)
        media_player.volume_set(
            entity_id=self.entity_id, volume_level=wanted, blocking=True
        )

        # Music Assistant scales the volume of a speaker with volume limits and drops
        # the fraction both ways, so the level can come back 0.01 lower. Then a level
        # 0.01 higher gives the wanted level.
        # The start level 0.01 can still be in the state, so wait for a higher level.
        task.wait_until(
            state_trigger=f"({self.entity_id}.volume_level or 0) > 0.015", timeout=3
        )
        reported = self.state(attr='volume_level', default=None)
        if reported is not None and reported < wanted - 0.001:
            media_player.volume_set(
                entity_id=self.entity_id,
                volume_level=min(1.0, round(wanted + 0.01, 2)),
                blocking=True,
            )

    def _wait_volume(self):
        volume = self.volume()
        delay = 0.25
        # wait at most 10 s for the speaker to report its volume
        for _ in range(int(10 / delay)):
            if volume is not None:
                break
            task.sleep(delay)
            volume = self.volume()
        return volume

    @staticmethod
    def turn_on_many(entity_ids):
        # Start the speakers at the same time: each start waits for its own speaker.
        tasks = []
        for entity_id in entity_ids:
            tasks.append(task.create(_turn_on_entity, entity_id))
        if tasks:
            task.wait(tasks)

    def media_title(self):
        return self.state('media_title')

    def media_content_id(self):
        return self.state('media_content_id')

    def media_artist(self):
        return self.state('media_artist')

    def media_album_name(self):
        return self.state('media_album_name')

    def media_album_artist(self):
        return self.state('media_album_artist')

    def media_content_type(self):
        return self.state('media_content_type')  # music

    def media_app_id(self):
        return self.state('app_id')  # music_assistant

    def media_shuffle(self):
        return self.state('shuffle')

    def media_repeat(self):
        return self.state('repeat')


def _turn_on_entity(entity_id):
    entity(entity_id).turn_on()


# # off
# {'entity_id': 'media_player.shower_speaker',
#  'state': 'off',
#  'attributes': {
#    'device_class': 'speaker',
#    'friendly_name':
#        'Shower Speaker',
#    'supported_features': "<MediaPlayerEntityFeature.PAUSE|VOLUME_SET|VOLUME_MUTE|TURN_ON|TURN_OFF|PLAY_MEDIA|STOP|PLAY|BROWSE_MEDIA: 152461>"
#  },
#  'last_changed': '2024-03-19T10:07:27.799435+00:00',
#  'last_updated': '2024-03-19T10:07:27.799435+00:00',}

# # on
# {
#     'entity_id': 'media_player.shower_speaker',
#     'state': 'idle',
#     'attributes': {
#         'volume_level': 0.3500000238418579,
#         'is_volume_muted': False,
#         'media_content_type': "<MediaType.MUSIC: 'music'>",
#         'media_position_updated_at': "datetime.datetime(2024, 3, 19, 16, 39, 40, 652720, tzinfo=datetime.timezone.utc)",
#         'app_id': 'CC1AD845',
#         'app_name': 'Default Media Receiver',
#         'entity_picture_local': None,
#         'device_class': 'speaker',
#         'friendly_name': 'Shower Speaker',
#         'supported_features': "<MediaPlayerEntityFeature.PAUSE|VOLUME_SET|VOLUME_MUTE|TURN_ON|TURN_OFF|PLAY_MEDIA|STOP|PLAY|BROWSE_MEDIA: 152461>"},
#     'last_changed': '2024-03-19T16:39:40.555070+00:00',
#     'last_updated': '2024-03-19T16:39:40.652962+00:00',
# }
