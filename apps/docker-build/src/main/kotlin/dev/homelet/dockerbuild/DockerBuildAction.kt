package dev.homelet.dockerbuild

import com.intellij.openapi.actionSystem.ActionUpdateThread
import com.intellij.openapi.actionSystem.AnAction
import com.intellij.openapi.actionSystem.AnActionEvent
import com.intellij.openapi.actionSystem.Presentation
import com.intellij.openapi.project.DumbAware
import com.intellij.openapi.ui.Messages
import org.jetbrains.plugins.terminal.TerminalToolWindowManager

/**
 * Toolbar action that runs `sudo docker build .` in the integrated terminal when a
 * `Dockerfile` exists in the project root.
 */
class DockerBuildAction : AnAction(), DumbAware {

    override fun getActionUpdateThread(): ActionUpdateThread = ActionUpdateThread.BGT

    override fun update(event: AnActionEvent) {
        val project = event.project
        val hasProject = project != null && !project.isDefault && !project.isDisposed
        val hasDockerfile = hasProject && DockerProjectDetector.findDockerfileRoot(project) != null
        applyPresentation(event.presentation, hasProject = hasProject, hasDockerfile = hasDockerfile)
    }

    override fun actionPerformed(event: AnActionEvent) {
        val project = event.project ?: return
        val projectRoot = DockerProjectDetector.findDockerfileRoot(project)
        if (projectRoot == null) {
            Messages.showInfoMessage(
                project,
                "No ${DockerProjectDetector.DOCKERFILE_NAME} found in the project root.",
                "Docker Build",
            )
            return
        }

        try {
            val terminalManager = TerminalToolWindowManager.getInstance(project)
            val widget = terminalManager.createShellWidget(
                projectRoot.toString(),
                "Docker Build",
                true,
                true,
            )
            widget.sendCommandToExecute(DockerProjectDetector.DOCKER_BUILD_COMMAND)
        } catch (error: Exception) {
            Messages.showErrorDialog(
                project,
                "Could not start Docker build in Terminal: ${error.message}",
                "Docker Build",
            )
        }
    }

    companion object {
        internal fun applyPresentation(
            presentation: Presentation,
            hasProject: Boolean,
            hasDockerfile: Boolean,
        ) {
            presentation.isVisible = hasProject
            presentation.isEnabled = hasProject && hasDockerfile
            presentation.description = if (hasProject && hasDockerfile) {
                "Run ${DockerProjectDetector.DOCKER_BUILD_COMMAND} in the project root terminal"
            } else {
                "Requires a ${DockerProjectDetector.DOCKERFILE_NAME} in the project root"
            }
        }
    }
}
