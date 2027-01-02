"""Read-only screening of projected features. Not a scene validator."""
def screen(row):
    f = {key: float(value) for key, value in row.items()
         if key not in ('id', 'view', 'group', 'split')}
    # A weak sill at an occluded site cannot establish a floor-length window.
    window = 'clear'
    if f['jamb'] < 12 or f['sill'] < 16:
        window = 'review'
        if (f['jamb'] >= 12 and f['support'] >= .7 and
                f['ext'] >= 15 and f['under'] >= 12):
            window = 'flag'
    door = 'flag' if f['green'] >= .01 else 'clear'
    light = 'flag' if f['warm'] >= .6 else 'clear'
    end = 'clear'
    if row['view'] == 'P':
        end = 'flag' if f['sky'] < .35 else 'review' if f['sky'] < .65 else 'clear'
    elif row['view'] == 'Q':
        end = 'flag' if f['sky'] > .65 else 'review' if f['sky'] > .35 else 'clear'
    else:
        raise ValueError('unknown reference view')
    seams = {}
    for s in ('1', '2'):
        seams['seam' + s] = ('review' if f['peak'+s] < 4 else
                            'flag' if abs(f['d'+s]) > 2 else 'clear')
    return dict(window=window, door=door, end=end, light=light, **seams)
