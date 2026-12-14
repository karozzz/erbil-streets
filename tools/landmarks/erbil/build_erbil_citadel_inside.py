"""The inside of the Erbil Citadel as its own model, on the frame of `erbil_citadel` (sites/erbil_citadel.json).

Everything on top of the mound: the ground (earth, granite setts on the main street, the squares and the paved lanes),
the honeycomb of courtyard houses and ruins along the alleys, the named places, the mosque with its minaret, the hammam,
the flagpole, the squares' furniture and the archaeological dig. The rim houses, the gates and the ramps are the model
`erbil_citadel`. One builder makes both: this file runs build_erbil_citadel.py with PART = 'inside'.
"""
exec(compile(open('/Users/karoz/Documents/ErbilLandmarks/blender/build_erbil_citadel.py').read(), 'build_erbil_citadel', 'exec'), globals())
ID = 'erbil_citadel_inside'
PART = 'inside'
