variable "prefix" {
  type        = string
  default     = "poszeidon"
  description = "Erőforrás név prefix."
}

variable "location" {
  type        = string
  default     = "westeurope"
  description = "Azure régió."
}

variable "tags" {
  type    = map(string)
  default = { project = "poszeidon-ahk", managed_by = "terraform" }
}

variable "vm_size" {
  type        = string
  default     = "Standard_D2s_v5"
  description = "Spot worker VM méret (Office + Poszeidon + desktop session headroom)."
}

variable "admin_username" {
  type    = string
  default = "poszadmin"
}

variable "on_prem_gateway_ip" {
  type        = string
  default     = ""
  description = "Site-to-site VPN gateway publikus IP-je a Poszeidon szerver eléréséhez (opcionális)."
}

variable "directus_url" {
  type        = string
  description = "A Directus backend elérhetősége, amit a workerek hívnak."
}
