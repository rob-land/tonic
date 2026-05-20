import sys

from tonic.application import TonicApplication
from tonic.logging_setup import configure_logging


def main(argv=None):
    configure_logging()
    app = TonicApplication()
    return app.run(argv if argv is not None else sys.argv)


if __name__ == "__main__":
    sys.exit(main())
