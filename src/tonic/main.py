import sys

from tonic.application import TonicApplication


def main(argv=None):
    app = TonicApplication()
    return app.run(argv if argv is not None else sys.argv)


if __name__ == "__main__":
    sys.exit(main())
