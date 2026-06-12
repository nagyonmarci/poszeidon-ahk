"""LoginWorkflow using declarative steps."""
from .workflow import Workflow, register
from .steps import click, set_text
import time
from ..config import Config


@register
class LoginWorkflow(Workflow):
    name = "login"

    def base_steps(self):
        return [
            set_text("edit_user", "user", screen="login"),
            set_text("edit_pass", "password", screen="login"),
            click("btn_login", screen="login", critical=True, appears=("erkeztetes", "btn_uj")),
        ]

    def run(self):
        """Direct run for app.login() - uses full step engine."""
        from .workflow import RowContext
        config = Config.load()
        ctx = RowContext(
            row=0,
            row_data={"user": config.credentials.username or "user",
                      "password": config.credentials.password or "password"},
            app=self.app,
            table=None
        )
        for step in self.base_steps():
            from .steps import run_step
            run_step(step, ctx, self.logger)
        time.sleep(2.0)  # wait for main screen
        return True
