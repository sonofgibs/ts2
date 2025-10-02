#
#   Copyright (C) 2008-2015 by Nicolas Piganeau
#   npi@m4x.org
#
#   This program is free software; you can redistribute it and/or modify
#   it under the terms of the GNU General Public License as published by
#   the Free Software Foundation; either version 2 of the License, or
#   (at your option) any later version.
#
#   This program is distributed in the hope that it will be useful,
#   but WITHOUT ANY WARRANTY; without even the implied warranty of
#   MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
#   GNU General Public License for more details.
#
#   You should have received a copy of the GNU General Public License
#   along with this program; if not, write to the
#   Free Software Foundation, Inc.,
#   59 Temple Place - Suite 330, Boston, MA  02111-1307, USA.
#

import sys
import traceback
import os

from Qt import QtCore, QtWidgets, Qt

from ts2.gui import servicelistview
from ts2.network import DownloadManager
from ts2.utils import settings

translate = QtWidgets.qApp.translate


class ExceptionDialog:
    """A Dialog box for displaying exception information
    """

    @staticmethod
    def popupException(parent, exception=None):
        """Displays a dialog with all the information about the exception and
        the traceback."""
        title = translate("ExceptionDialog", "Error")
        message = ""
        if exception is not None:
            message = str(exception) + "\n\n"
            message += message.join(traceback.format_tb(sys.exc_info()[2]))
        else:
            message += message.join(traceback.format_exc())
        return QtWidgets.QMessageBox.critical(parent, title, message)


class PropertiesDialog(QtWidgets.QDialog):
    """Dialog box for editing simulation properties during the game."""

    def __init__(self, parent, simulation):
        """Constructor for the PropertiesDialog class."""
        super().__init__(parent)
        self.simulation = simulation
        self.setWindowTitle(self.tr("Simulation properties"))
        titleLabel = QtWidgets.QLabel(self)
        titleLabel.setText("<u>" +
                           self.tr("Simulation title:") +
                           "</u>")
        titleText = QtWidgets.QLabel(simulation.option("title"), self)
        hlayout = QtWidgets.QHBoxLayout()
        hlayout.addWidget(titleLabel)
        hlayout.addWidget(titleText)
        hlayout.addStretch()
        descriptionLabel = QtWidgets.QLabel(self)
        descriptionLabel.setText("<u>" +
                                 self.tr("Description:") +
                                 "</u>")
        descriptionText = QtWidgets.QTextEdit(self)
        descriptionText.setReadOnly(True)
        descriptionText.setText(simulation.option("description"))
        optionsLabel = QtWidgets.QLabel(self)
        optionsLabel.setText("<u>" + self.tr("Options:") + "</u>")
        tibOptionCB = QtWidgets.QCheckBox(self)
        tibOptionCB.stateChanged.connect(self.changeTIB)
        tibOptionCB.setChecked(
            int(simulation.option("trackCircuitBased")) != 0)
        optionLayout = QtWidgets.QFormLayout()
        optionLayout.addRow(self.tr("Play simulation with track circuits"),
                            tibOptionCB)
        buttonBox = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok)
        layout = QtWidgets.QVBoxLayout()
        layout.addLayout(hlayout)
        layout.addWidget(descriptionLabel)
        layout.addWidget(descriptionText)
        layout.addWidget(optionsLabel)
        layout.addLayout(optionLayout)
        layout.addWidget(buttonBox)
        self.setLayout(layout)
        buttonBox.accepted.connect(self.accept)

    @QtCore.pyqtSlot(int)
    def changeTIB(self, checkState):
        """Changes the trackItemBased Option."""
        if checkState == Qt.Checked:
            self.simulation.setOption("trackCircuitBased", 1)
        else:
            self.simulation.setOption("trackCircuitBased", 0)


class ServiceAssignDialog(QtWidgets.QDialog):
    """TODO Document ServiceAssignDialog"""

    def __init__(self, parent, simulation):
        super().__init__(parent)
        self.setWindowTitle(
            self.tr("Choose a service to assign to this train")
        )
        self.serviceListView = servicelistview.ServiceListView(self)
        self.serviceListView.setupServiceList(simulation)
        buttonBox = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
        )
        layout = QtWidgets.QVBoxLayout()
        layout.addWidget(self.serviceListView)
        layout.addWidget(buttonBox)
        self.setLayout(layout)
        self.resize(600, 300)
        buttonBox.accepted.connect(self.accept)
        buttonBox.rejected.connect(self.reject)

    def getServiceCode(self):
        index = self.serviceListView.selectionModel().selection().indexes()[0]
        if index.isValid():
            return index.data()
        else:
            return ""

    @staticmethod
    def reassignServiceToTrain(simulation, trainId):
        """Reassigns a service to the train given by trainId by poping-up a
        reassignServiceDialog."""
        sad = ServiceAssignDialog(simulation.simulationWindow, simulation)
        if sad.exec_() == QtWidgets.QDialog.Accepted:
            newServiceCode = sad.getServiceCode()
            if newServiceCode != "":
                train = simulation.trains[trainId]
                train.serviceCode = newServiceCode


class DownloadSimulationDialog(QtWidgets.QDialog):
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(self.tr("Download Simulations"))
        self.resize(700, 500)
        
        self.download_manager = DownloadManager(self)
        self.simulations = []
        self.current_download = None
        
        self.download_manager.listFetched.connect(self.on_list_fetched)
        self.download_manager.progressChanged.connect(self.on_progress_changed)
        self.download_manager.downloadComplete.connect(self.on_download_complete)
        self.download_manager.downloadError.connect(self.on_download_error)
        
        self._init_ui()
        self._load_settings()
    
    def _init_ui(self):
        layout = QtWidgets.QVBoxLayout()
        
        server_group = QtWidgets.QGroupBox(self.tr("Server Settings"))
        server_layout = QtWidgets.QHBoxLayout()
        
        server_layout.addWidget(QtWidgets.QLabel(self.tr("Server URL:")))
        self.server_url_edit = QtWidgets.QLineEdit()
        self.server_url_edit.setPlaceholderText(
            self.tr("http://example.com/simulations")
        )
        server_layout.addWidget(self.server_url_edit)
        
        self.refresh_button = QtWidgets.QPushButton(self.tr("Refresh List"))
        self.refresh_button.clicked.connect(self.fetch_simulation_list)
        server_layout.addWidget(self.refresh_button)
        
        server_group.setLayout(server_layout)
        layout.addWidget(server_group)
        
        list_group = QtWidgets.QGroupBox(self.tr("Available Simulations"))
        list_layout = QtWidgets.QVBoxLayout()
        
        self.simulation_list = QtWidgets.QTableWidget()
        self.simulation_list.setColumnCount(3)
        self.simulation_list.setHorizontalHeaderLabels([
            self.tr("Name"), 
            self.tr("Description"), 
            self.tr("Size")
        ])
        self.simulation_list.horizontalHeader().setStretchLastSection(False)
        self.simulation_list.horizontalHeader().setSectionResizeMode(
            0, QtWidgets.QHeaderView.ResizeToContents
        )
        self.simulation_list.horizontalHeader().setSectionResizeMode(
            1, QtWidgets.QHeaderView.Stretch
        )
        self.simulation_list.horizontalHeader().setSectionResizeMode(
            2, QtWidgets.QHeaderView.ResizeToContents
        )
        self.simulation_list.setSelectionBehavior(
            QtWidgets.QAbstractItemView.SelectRows
        )
        self.simulation_list.setSelectionMode(
            QtWidgets.QAbstractItemView.SingleSelection
        )
        list_layout.addWidget(self.simulation_list)
        
        list_group.setLayout(list_layout)
        layout.addWidget(list_group)
        
        progress_group = QtWidgets.QGroupBox(self.tr("Download Progress"))
        progress_layout = QtWidgets.QVBoxLayout()
        
        self.status_label = QtWidgets.QLabel(self.tr("Ready"))
        progress_layout.addWidget(self.status_label)
        
        self.progress_bar = QtWidgets.QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        progress_layout.addWidget(self.progress_bar)
        
        progress_group.setLayout(progress_layout)
        layout.addWidget(progress_group)
        
        button_layout = QtWidgets.QHBoxLayout()
        
        self.download_button = QtWidgets.QPushButton(self.tr("Download Selected"))
        self.download_button.clicked.connect(self.download_selected)
        self.download_button.setEnabled(False)
        button_layout.addWidget(self.download_button)
        
        self.settings_button = QtWidgets.QPushButton(self.tr("Settings"))
        self.settings_button.clicked.connect(self.show_settings)
        button_layout.addWidget(self.settings_button)
        
        button_layout.addStretch()
        
        self.close_button = QtWidgets.QPushButton(self.tr("Close"))
        self.close_button.clicked.connect(self.accept)
        button_layout.addWidget(self.close_button)
        
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        self.simulation_list.itemSelectionChanged.connect(
            self.on_selection_changed
        )
    
    def _load_settings(self):
        server_url = settings.get_server_url()
        self.server_url_edit.setText(server_url)
        
        timeout = settings.get_connection_timeout()
        self.download_manager.set_timeout(timeout)
    
    def fetch_simulation_list(self):
        server_url = self.server_url_edit.text().strip()
        
        if not server_url:
            QtWidgets.QMessageBox.warning(
                self,
                self.tr("No Server URL"),
                self.tr("Please enter a server URL.")
            )
            return
        
        settings.set_server_url(server_url)
        
        self.refresh_button.setEnabled(False)
        self.download_button.setEnabled(False)
        self.status_label.setText(self.tr("Fetching simulation list..."))
        self.progress_bar.setValue(0)
        QtWidgets.QApplication.setOverrideCursor(Qt.WaitCursor)
        
        try:
            self.download_manager.fetch_simulation_list(server_url)
        except Exception as e:
            QtWidgets.QApplication.restoreOverrideCursor()
            self.refresh_button.setEnabled(True)
            self.status_label.setText(self.tr("Error: ") + str(e))
            QtWidgets.QMessageBox.critical(
                self,
                self.tr("Connection Error"),
                self.tr("Failed to fetch simulation list:\n\n") + str(e)
            )
    
    def on_list_fetched(self, sim_list):
        QtWidgets.QApplication.restoreOverrideCursor()
        self.refresh_button.setEnabled(True)
        
        self.simulations = sim_list
        self.simulation_list.setRowCount(0)
        
        for sim in sim_list:
            row = self.simulation_list.rowCount()
            self.simulation_list.insertRow(row)
            
            name = sim.get('name', 'Unknown')
            description = sim.get('description', '')
            size = sim.get('size', 'Unknown')
            
            self.simulation_list.setItem(row, 0, 
                                         QtWidgets.QTableWidgetItem(name))
            self.simulation_list.setItem(row, 1, 
                                         QtWidgets.QTableWidgetItem(description))
            self.simulation_list.setItem(row, 2, 
                                         QtWidgets.QTableWidgetItem(str(size)))
        
        self.status_label.setText(
            self.tr(f"Found {len(sim_list)} simulation(s)")
        )
    
    def on_selection_changed(self):
        has_selection = len(self.simulation_list.selectedItems()) > 0
        self.download_button.setEnabled(has_selection)
    
    def download_selected(self):
        selected_rows = self.simulation_list.selectionModel().selectedRows()
        
        if not selected_rows:
            return
        
        row = selected_rows[0].row()
        if row < 0 or row >= len(self.simulations):
            return
        
        simulation = self.simulations[row]
        url = simulation.get('url')
        name = simulation.get('name', 'simulation')
        
        if not url:
            QtWidgets.QMessageBox.warning(
                self,
                self.tr("Invalid Simulation"),
                self.tr("The selected simulation has no download URL.")
            )
            return
        
        download_dir = settings.get_download_dir()
        
        if not os.path.isabs(download_dir):
            download_dir = os.path.join(os.getcwd(), download_dir)
        
        filename = simulation.get('filename', name + '.ts2')
        
        self.current_download = filename
        self.download_button.setEnabled(False)
        self.refresh_button.setEnabled(False)
        self.status_label.setText(
            self.tr(f"Downloading {filename}...")
        )
        self.progress_bar.setValue(0)
        
        QtCore.QTimer.singleShot(0, lambda: self._start_download(
            url, download_dir, filename
        ))
    
    def _start_download(self, url, download_dir, filename):
        try:
            self.download_manager.download_simulation(
                url, download_dir, filename
            )
        except Exception as e:
            self.on_download_error(str(e))
    
    def on_progress_changed(self, downloaded, total):
        if total > 0:
            percent = int((downloaded / total) * 100)
            self.progress_bar.setValue(percent)
            
            downloaded_mb = downloaded / (1024 * 1024)
            total_mb = total / (1024 * 1024)
            self.status_label.setText(
                self.tr(f"Downloading {self.current_download}: "
                       f"{downloaded_mb:.2f} MB / {total_mb:.2f} MB")
            )
    
    def on_download_complete(self, file_path):
        self.progress_bar.setValue(100)
        self.status_label.setText(
            self.tr(f"Download complete: {os.path.basename(file_path)}")
        )
        
        self.download_button.setEnabled(True)
        self.refresh_button.setEnabled(True)
        
        QtWidgets.QMessageBox.information(
            self,
            self.tr("Download Complete"),
            self.tr(f"Simulation downloaded successfully:\n\n{file_path}")
        )
        
        self.current_download = None
    
    def on_download_error(self, error_message):
        self.progress_bar.setValue(0)
        self.status_label.setText(self.tr("Error: ") + error_message)
        
        self.download_button.setEnabled(True)
        self.refresh_button.setEnabled(True)
        
        QtWidgets.QMessageBox.critical(
            self,
            self.tr("Download Error"),
            self.tr("Failed to download simulation:\n\n") + error_message
        )
        
        self.current_download = None
    
    def show_settings(self):
        dialog = NetworkSettingsDialog(self)
        if dialog.exec_() == QtWidgets.QDialog.Accepted:
            self._load_settings()


class NetworkSettingsDialog(QtWidgets.QDialog):
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(self.tr("Network Settings"))
        self.resize(500, 300)
        
        self._init_ui()
        self._load_settings()
    
    def _init_ui(self):
        layout = QtWidgets.QFormLayout()
        
        self.server_url_edit = QtWidgets.QLineEdit()
        self.server_url_edit.setPlaceholderText(
            self.tr("http://example.com/simulations")
        )
        layout.addRow(self.tr("Server URL:"), self.server_url_edit)
        
        self.download_dir_edit = QtWidgets.QLineEdit()
        download_layout = QtWidgets.QHBoxLayout()
        download_layout.addWidget(self.download_dir_edit)
        browse_button = QtWidgets.QPushButton(self.tr("Browse..."))
        browse_button.clicked.connect(self.browse_directory)
        download_layout.addWidget(browse_button)
        layout.addRow(self.tr("Download Directory:"), download_layout)
        
        self.timeout_spin = QtWidgets.QSpinBox()
        self.timeout_spin.setMinimum(5)
        self.timeout_spin.setMaximum(300)
        self.timeout_spin.setSuffix(self.tr(" seconds"))
        layout.addRow(self.tr("Connection Timeout:"), self.timeout_spin)
        
        self.auto_check_cb = QtWidgets.QCheckBox(
            self.tr("Automatically check for new simulations on startup")
        )
        layout.addRow("", self.auto_check_cb)
        
        layout.addRow(QtWidgets.QLabel(""))
        
        info_label = QtWidgets.QLabel(
            self.tr("Note: The server should provide a 'simulations.json' file "
                   "with a list of available simulations.")
        )
        info_label.setWordWrap(True)
        info_label.setStyleSheet("color: gray; font-style: italic;")
        layout.addRow(info_label)
        
        button_box = QtWidgets.QDialogButtonBox(
            QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel
        )
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addRow(button_box)
        
        self.setLayout(layout)
    
    def _load_settings(self):
        self.server_url_edit.setText(settings.get_server_url())
        self.download_dir_edit.setText(settings.get_download_dir())
        self.timeout_spin.setValue(settings.get_connection_timeout())
        self.auto_check_cb.setChecked(settings.get_auto_check_updates())
    
    def browse_directory(self):
        directory = QtWidgets.QFileDialog.getExistingDirectory(
            self,
            self.tr("Select Download Directory"),
            self.download_dir_edit.text()
        )
        if directory:
            self.download_dir_edit.setText(directory)
    
    def accept(self):
        settings.set_server_url(self.server_url_edit.text().strip())
        settings.set_download_dir(self.download_dir_edit.text().strip())
        settings.set_connection_timeout(self.timeout_spin.value())
        settings.set_auto_check_updates(self.auto_check_cb.isChecked())
        
        super().accept()
