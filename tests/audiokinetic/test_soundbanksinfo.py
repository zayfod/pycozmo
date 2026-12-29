import io

import pytest

import pycozmo


class TestLoadSoundbanksInfo:

    def test_invalid(self) -> None:
        f = io.StringIO("")
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticFormatError):
            pycozmo.audiokinetic.soundbanksinfo.load_soundbanksinfo(f)

    @pytest.mark.parametrize("field", [
        '<StreamedFiles><File Id="bad"/></StreamedFiles>',
        '<SoundBanks><SoundBank Id="bad"/></SoundBanks>',
        '<IncludedEvents><Event Id="bad"/></IncludedEvents>',
        '<ReferencedStreamedFiles><File Id="bad"/></ReferencedStreamedFiles>',
        '<IncludedMemoryFiles><File Id="bad"/></IncludedMemoryFiles>',
        '<IncludedMemoryFiles><File Id="12"><PrefetchSize>bad</PrefetchSize></File></IncludedMemoryFiles>',
    ])
    def test_invalid_number(self, field: str) -> None:
        if not field.startswith(("<StreamedFiles>", "<SoundBanks>")):
            bank = '<SoundBank Id="7"><ShortName>SFX</ShortName><Path>SFX.bnk</Path><ObjectPath>SFX</ObjectPath>'
            field = f"<SoundBanks>{bank}{field}</SoundBank></SoundBanks>"
        dump = f"<SoundBanksInfo>{field}</SoundBanksInfo>"
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticFormatError, match="bad"):
            pycozmo.audiokinetic.soundbanksinfo.load_soundbanksinfo(io.StringIO(dump))

    def test_unknown_streamed_file(self) -> None:
        dump = """<SoundBanksInfo><SoundBanks><SoundBank Id="7">
            <ShortName>SFX</ShortName><Path>SFX.bnk</Path><ObjectPath>SFX</ObjectPath>
            <ReferencedStreamedFiles><File Id="42"/></ReferencedStreamedFiles>
        </SoundBank></SoundBanks></SoundBanksInfo>"""
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticFormatError, match="42"):
            pycozmo.audiokinetic.soundbanksinfo.load_soundbanksinfo(io.StringIO(dump))

    def test_empty(self) -> None:
        dump = r"""
<SoundBanksInfo Platform="Android" BasePlatform="Android" SchemaVersion="11" SoundbankVersion="120">
    <SoundBanks>
    </SoundBanks>
</SoundBanksInfo>
"""
        f = io.StringIO(dump)
        objs = pycozmo.audiokinetic.soundbanksinfo.load_soundbanksinfo(f)
        assert len(objs) == 0

    def test_duplicate_soundbank(self) -> None:
        soundbank = r"""
        <SoundBank Id="393239870" Language="SFX">
            <ObjectPath>\SoundBanks\Default Work Unit\SFX</ObjectPath>
            <ShortName>SFX</ShortName>
            <Path>SFX.bnk</Path>
        </SoundBank>"""
        dump = f"<SoundBanksInfo><SoundBanks>{soundbank}{soundbank}</SoundBanks></SoundBanksInfo>"
        with pytest.raises(pycozmo.audiokinetic.exception.AudioKineticFormatError):
            pycozmo.audiokinetic.soundbanksinfo.load_soundbanksinfo(io.StringIO(dump))

    def test_soundbankinfo(self) -> None:
        dump = r"""
<SoundBanksInfo Platform="Android" BasePlatform="Android" SchemaVersion="11" SoundbankVersion="120">
    <SoundBanks>
        <SoundBank Id="393239870" Language="SFX">
            <ObjectPath>\SoundBanks\Default Work Unit\SFX</ObjectPath>
            <ShortName>SFX</ShortName>
            <Path>SFX.bnk</Path>
        </SoundBank>
    </SoundBanks>
</SoundBanksInfo>
"""
        f = io.StringIO(dump)
        objs = pycozmo.audiokinetic.soundbanksinfo.load_soundbanksinfo(f)
        assert len(objs) == 1
        soundbank = objs[393239870]
        assert isinstance(soundbank, pycozmo.audiokinetic.soundbanksinfo.SoundBankInfo)
        assert soundbank.id == 393239870
        assert soundbank.name == "SFX"
        assert soundbank.path == "SFX.bnk"
        assert soundbank.language == "SFX"
        assert soundbank.object_path == r"\SoundBanks\Default Work Unit\SFX"

    def test_eventinfo(self) -> None:
        dump = r"""
<SoundBanksInfo Platform="Android" BasePlatform="Android" SchemaVersion="11" SoundbankVersion="120">
    <SoundBanks>
        <SoundBank Id="393239870" Language="SFX">
            <ObjectPath>\SoundBanks\Default Work Unit\SFX</ObjectPath>
            <ShortName>SFX</ShortName>
            <Path>SFX.bnk</Path>
            <IncludedEvents>
                <Event Id="72626837" Name="Play__Codelab__SFX_Alien_Invasion_UFO"
                    ObjectPath="\Events\Gameplay_SFX\Codelab__SFX\Play__Codelab__SFX_Alien_Invasion_UFO"/>
            </IncludedEvents>
        </SoundBank>
    </SoundBanks>
</SoundBanksInfo>
"""
        f = io.StringIO(dump)
        objs = pycozmo.audiokinetic.soundbanksinfo.load_soundbanksinfo(f)
        assert len(objs) == 2
        event = objs[72626837]
        assert isinstance(event, pycozmo.audiokinetic.soundbanksinfo.EventInfo)
        assert event.soundbank_id == 393239870
        assert event.id == 72626837
        assert event.name == "Play__Codelab__SFX_Alien_Invasion_UFO"
        assert event.object_path == r"\Events\Gameplay_SFX\Codelab__SFX\Play__Codelab__SFX_Alien_Invasion_UFO"

    def test_fileinfo_embedded(self) -> None:
        dump = r"""
<SoundBanksInfo Platform="Android" BasePlatform="Android" SchemaVersion="11" SoundbankVersion="120">
    <SoundBanks>
        <SoundBank Id="393239870" Language="SFX">
            <ObjectPath>\SoundBanks\Default Work Unit\SFX</ObjectPath>
            <ShortName>SFX</ShortName>
            <Path>SFX.bnk</Path>
            <IncludedMemoryFiles>
                <File Id="26755609" Language="SFX">
                    <ShortName>Codelab__SFX_General_Negative.wav</ShortName>
                    <Path>SFX\Codelab__SFX_General_Negative_4B76E3B5.wem</Path>
                    <PrefetchSize>4084</PrefetchSize>
                </File>
            </IncludedMemoryFiles>
        </SoundBank>
    </SoundBanks>
</SoundBanksInfo>
"""
        f = io.StringIO(dump)
        objs = pycozmo.audiokinetic.soundbanksinfo.load_soundbanksinfo(f)
        assert len(objs) == 2
        file = objs[26755609]
        assert isinstance(file, pycozmo.audiokinetic.soundbanksinfo.FileInfo)
        assert file.soundbank_id == 393239870
        assert file.id == 26755609
        assert file.name == "Codelab__SFX_General_Negative.wav"
        assert file.path == r"SFX\Codelab__SFX_General_Negative_4B76E3B5.wem"
        assert file.embedded is True
        assert file.prefetch_size == 4084

    def test_fileinfo_streamed(self) -> None:
        dump = r"""
<SoundBanksInfo Platform="Android" BasePlatform="Android" SchemaVersion="11" SoundbankVersion="120">
    <StreamedFiles>
        <File Id="26755609" Language="SFX">
            <ShortName>Codelab__SFX_General_Negative.wav</ShortName>
            <Path>SFX\Codelab__SFX_General_Negative_4B76E3B5.wem</Path>
        </File>
    </StreamedFiles>
    <SoundBanks>
        <SoundBank Id="393239870" Language="SFX">
            <ObjectPath>\SoundBanks\Default Work Unit\SFX</ObjectPath>
            <ShortName>SFX</ShortName>
            <Path>SFX.bnk</Path>
            <ReferencedStreamedFiles>
                <File Id="26755609"/>
            </ReferencedStreamedFiles>
        </SoundBank>
    </SoundBanks>
</SoundBanksInfo>
"""
        f = io.StringIO(dump)
        objs = pycozmo.audiokinetic.soundbanksinfo.load_soundbanksinfo(f)
        assert len(objs) == 2
        file = objs[26755609]
        assert isinstance(file, pycozmo.audiokinetic.soundbanksinfo.FileInfo)
        assert file.soundbank_id == 393239870
        assert file.id == 26755609
        assert file.name == "Codelab__SFX_General_Negative.wav"
        assert file.path == r"SFX\Codelab__SFX_General_Negative_4B76E3B5.wem"
        assert file.embedded is False
        assert file.prefetch_size == -1
