# GUI 1.8.2 – Setup consent, default language and preview corrections (30.12.2026)

- The green Download required components button is itself the explicit consent. No second confirmation popup is displayed.
- Adjacent status text describes creation of the private Python environment, the required packages (NumPy, SciPy, trimesh, Matplotlib, Pillow), internet requirement and that nothing happens before the click.
- Bundled default language is English. A user-selected language is still saved in app settings.
- Rear-wall projection lower edges align with the actual minimum Z coordinate of the STL or occupied Blueprint cells, not Z=0.
- Clicking the STL or Blueprint tab is an explicit opt-in to rendering if the preview checkbox was off. The Blueprint tab sets its mode first and schedules exactly one BP render. The Preview Blueprint result action uses the same path.
- No changes to the production STL conversion algorithm or BP serialization.
