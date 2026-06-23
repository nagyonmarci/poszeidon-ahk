# Golden image build: Windows + Office + Poszeidon kliens + AutoHotkey v2 +
# Python + agent + autologon. A Compute Gallery-be publikál.
#
#   packer init .
#   packer build -var-file=worker.pkrvars.hcl windows-worker.pkr.hcl
packer {
  required_plugins {
    azure = {
      source  = "github.com/hashicorp/azure"
      version = ">= 2.0.0"
    }
  }
}

variable "subscription_id" { type = string }
variable "resource_group" { type = string }
variable "gallery_name" { type = string }
variable "image_name" { type = string, default = "windows-worker" }
variable "location" { type = string, default = "westeurope" }

source "azure-arm" "worker" {
  subscription_id = var.subscription_id

  managed_image_resource_group_name = var.resource_group
  managed_image_name                = "${var.image_name}-base"

  os_type         = "Windows"
  image_publisher = "MicrosoftWindowsDesktop"
  image_offer     = "windows-11"
  image_sku       = "win11-23h2-pro"
  vm_size         = "Standard_D2s_v5"
  location        = var.location

  communicator   = "winrm"
  winrm_use_ssl  = true
  winrm_insecure = true
  winrm_timeout  = "10m"
  winrm_username = "packer"

  # Publikálás a Shared Image Gallery-be (verziózva).
  shared_image_gallery_destination {
    subscription   = var.subscription_id
    resource_group = var.resource_group
    gallery_name   = var.gallery_name
    image_name     = var.image_name
    image_version  = "1.0.0"
    replication_regions = [var.location]
  }
}

build {
  sources = ["source.azure-arm.worker"]

  # 1. Alap eszközök: AutoHotkey v2, Python, agent + repo lib/workflows.
  provisioner "powershell" {
    script = "scripts/install-tools.ps1"
  }

  # 2. Office + Poszeidon kliens telepítés (KÖRNYEZETFÜGGŐ — lásd README/risks).
  provisioner "powershell" {
    script = "scripts/install-apps.ps1"
  }

  # 3. Autologon + startup task (interaktív desktop a GUI automatizációhoz).
  provisioner "powershell" {
    script = "scripts/configure-autologon.ps1"
  }

  # 4. Sysprep generalize (Azure image).
  provisioner "powershell" {
    inline = [
      "& $env:SystemRoot\\System32\\Sysprep\\Sysprep.exe /oobe /generalize /quiet /quit",
      "while($true) { $i = Get-Item HKLM:\\SYSTEM\\Setup\\Status\\SysprepStatus; if($i.GetValue('GeneralizationState') -eq 7) { break }; Start-Sleep 5 }"
    ]
  }
}
