def pytest_addoption(parser):
    parser.addoption("--core-dir", default=None,
                     help="folder that holds the numba reference solver core.py; write it as --core-dir=FOLDER")
