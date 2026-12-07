from .demo import run_founding_demo
from .founding import default_data_dir

if __name__ == "__main__":
    print(run_founding_demo(default_data_dir()).render_text())
