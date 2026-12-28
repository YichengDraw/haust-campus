"""Entry point for all occupied rooms. Unit metres; local +Y faces the teaching wall."""
from math import pi
from .common import palette
from . import staff
from .fixtures import fixtures

def furnish(s,room):
    palette(s)
    fixtures(s,room)
    k=room['kind']
    if k=='meeting':
        if room['d']<5 and room['w']>5:
            with s.group((0,room['d'],0),rz=-pi/2):
                staff.meeting(s,dict(room,w=room['d'],d=room['w'],doors_end=[[room['d']-y,width] for y,width in room.get('doors',[])],doors=[],windows=[],right_windows=[]))
        else: staff.meeting(s,room)
    elif k=='office':
        from .office import office
        office(s,room)
    elif k=='nap':
        from .rest import nap
        nap(s,room)
    elif k in ('lab','computer'):
        from . import lab
        (lab.science if k=='lab' else lab.computer)(s,room)
    elif k in ('music','media'):
        from . import arts
        (arts.music if k=='music' else arts.media)(s,room)
    elif k=='class':
        from .teaching import room_class
        room_class(s,room)
    elif k in ('reading','art'):
        from . import studio
        (studio.reading if k=='reading' else studio.art)(s,room)
    elif k=='dining':
        from . import dining
        dining.dining(s,room)
    elif k in ('infirmary','wc'):
        from . import support
        (support.wc if k=='wc' else support.infirmary)(s,room)
