const { createApp } = Vue;

createApp({
  data() {
    return {
      API: '/api',
      authReady: false,
      authConfig: null,
      view: 'dashboard',
      loading: false,
      apiOnline: false,
      fallbackImage: 'https://images.unsplash.com/photo-1504674900247-0877df9cc836?w=700&auto=format&fit=crop',
      navItems: [
        { view: 'dashboard', label: 'Dashboard', icon: '📊' },
        { view: 'mozo', label: 'Mozo', icon: '🧑‍🍳' },
        { view: 'pedidos', label: 'Pedidos', icon: '📋' },
        { view: 'inventario', label: 'Inventario', icon: '📦' },
        { view: 'pagos', label: 'Pagos', icon: '🧾' },
        { view: 'reportes', label: 'Reportes', icon: '📈' },
        { view: 'facturacion', label: 'Facturación SUNAT', icon: '🧾' },
        { view: 'integraciones', label: 'Integraciones', icon: '🔗' },
        { view: 'crud', label: 'CRUD API', icon: '🧩' },
        { view: 'logs', label: 'Logs NoSQL', icon: '🪵' },
      ],
      products: [],
      availableProducts: [],
      categories: [],
      mesas: [],
      cart: [],
      productSearch: '',
      categoryFilter: '',
      searchTimer: null,
      orderForm: {
        id_mesa: null,
        comentario: '',
      },
      orders: [],
      orderStatusFilter: '',
      audit: null,
      inventory: [],
      inventoryMovements: [],
      inventoryForm: {
        id_producto: null,
        tipo_movimiento: 'entrada',
        cantidad: 1,
        motivo: 'Ajuste manual',
      },
      transactions: [],
      paymentForm: {
        id_pedido: null,
        metodo_pago: 'efectivo',
        referencia: '',
      },
      reports: {
        ventas: {},
        topProducts: [],
        stockBajo: [],
        ordersByStatus: [],
        fondoSocial: {},
      },
      reportFilters: {
        desde: '',
        hasta: '',
      },
      futureWork: [],
      integrationResult: null,
      sunatConfig: null,
      comprobantes: [],
      sunatForm: {
        ruc: '20123456789',
        id_pedido: null,
        tipo_comprobante: 'boleta',
        cliente: {
          tipo_documento: '1',
          numero_documento: '00000000',
          nombre: 'Cliente varios',
          direccion: 'Arequipa - Perú',
          email: '',
        },
        manualJson: '{\n  "tipo_comprobante": "boleta",\n  "cliente": {\n    "tipo_documento": "1",\n    "numero_documento": "00000000",\n    "nombre": "Cliente varios",\n    "direccion": "Arequipa - Perú"\n  },\n  "items": [\n    { "descripcion": "Menú demo", "cantidad": 1, "precio_unitario": 12, "subtotal": 12 }\n  ],\n  "subtotal": 12,\n  "igv": 0,\n  "total": 12\n}',
      },
      crudTables: [
        'roles', 'usuarios', 'oauth_cuentas', 'sesiones_api', 'categorias', 'mesas', 'productos', 'inventario',
        'pedidos', 'pedido_detalles', 'transacciones', 'inventario_movimientos', 'fondos_sociales', 'comprobantes_electronicos', 'integraciones'
      ],
      crudPk: {
        roles: 'id_rol', usuarios: 'id_usuario', oauth_cuentas: 'id_oauth', sesiones_api: 'id_sesion', categorias: 'id_categoria', mesas: 'id_mesa', productos: 'id_producto', inventario: 'id_inventario', pedidos: 'id_pedido', pedido_detalles: 'id_detalle', transacciones: 'id_transaccion', inventario_movimientos: 'id_movimiento', fondos_sociales: 'id_fondo', comprobantes_electronicos: 'id_comprobante', integraciones: 'id_integracion'
      },
      crudExamples: {
        roles: '{\n  "nombre": "cajero",\n  "descripcion": "Responsable de caja"\n}',
        usuarios: '{\n  "nombre": "Usuario Demo",\n  "email": "demo2@local.test",\n  "password_hash": "demo",\n  "id_rol": 1,\n  "activo": 1\n}',
        oauth_cuentas: '{\n  "id_usuario": 1,\n  "proveedor": "keycloak",\n  "proveedor_user_id": "demo-keycloak-sub",\n  "email": "demo.keycloak@test.com",\n  "nombre": "OIDC Demo"\n}',
        sesiones_api: '{\n  "id_usuario": 1,\n  "jti": "manual-session-demo",\n  "proveedor": "demo",\n  "expira_en": "2099-01-01 00:00:00"\n}',
        categorias: '{\n  "nombre": "Bebidas calientes",\n  "descripcion": "Infusiones y cafés",\n  "activo": 1\n}',
        mesas: '{\n  "codigo": "M-09",\n  "capacidad": 4,\n  "estado": "disponible"\n}',
        productos: '{\n  "id_categoria": 1,\n  "nombre": "Producto demo",\n  "descripcion": "Creado desde Vue",\n  "precio": 9.90,\n  "stock_minimo": 5,\n  "activo": 1\n}',
        inventario: '{\n  "id_producto": 1,\n  "stock_actual": 20,\n  "unidad_medida": "unidad"\n}',
        pedidos: '{\n  "id_usuario": 1,\n  "estado": "registrado",\n  "comentario": "Pedido creado por CRUD",\n  "subtotal": 0,\n  "impuesto": 0,\n  "descuento": 0,\n  "total": 0\n}',
        pedido_detalles: '{\n  "id_pedido": 1,\n  "id_producto": 1,\n  "cantidad": 1,\n  "precio_unitario": 10,\n  "subtotal": 10\n}',
        transacciones: '{\n  "id_pedido": 1,\n  "metodo_pago": "efectivo",\n  "monto": 10,\n  "estado": "pagado"\n}',
        inventario_movimientos: '{\n  "id_producto": 1,\n  "tipo_movimiento": "entrada",\n  "cantidad": 5,\n  "stock_anterior": 10,\n  "stock_nuevo": 15,\n  "motivo": "Registro manual"\n}',
        fondos_sociales: '{\n  "id_pedido": 1,\n  "porcentaje": 5,\n  "monto_base": 10,\n  "monto_aporte": 0.5,\n  "destino": "Ollas comunes"\n}',
        comprobantes_electronicos: '{\n  "tipo_comprobante": "boleta",\n  "codigo_tipo_comprobante": "03",\n  "serie": "B001",\n  "numero": "000001",\n  "cliente_tipo_documento": "1",\n  "cliente_nombre": "Cliente varios",\n  "subtotal": 12,\n  "igv": 0,\n  "total": 12,\n  "payload_json": "{}"\n}',
        integraciones: '{\n  "nombre": "API contable demo",\n  "tipo": "contabilidad",\n  "endpoint_base": "https://api.demo.local",\n  "estado": "planificado"\n}'
      },
      crud: {
        table: 'productos',
        rows: [],
        createJson: '',
        updateId: null,
        updateJson: '{\n  "activo": 1\n}',
      },
      logs: [],
      currentUser: null,
      toast: {
        show: false,
        type: 'ok',
        message: '',
      },
    };
  },

  computed: {
    activeTitle() {
      const item = this.navItems.find(i => i.view === this.view);
      return item ? `${item.icon} ${item.label}` : 'Estación de Pedidos';
    },
    cartTotal() {
      return this.cart.reduce((sum, item) => sum + Number(item.precio || 0) * Number(item.cantidad || 0), 0);
    },
    availableTables() {
      return this.mesas.filter(m => m.estado === 'disponible');
    },
    shownProducts() {
      let list = this.availableProducts;
      if (this.categoryFilter) {
        list = list.filter(p => Number(p.id_categoria) === Number(this.categoryFilter));
      }
      return list;
    },
    filteredOrders() {
      return this.orderStatusFilter
        ? this.orders.filter(o => o.estado === this.orderStatusFilter)
        : this.orders;
    },
    inventoryWithProducts() {
      return this.inventory.map(i => {
        const product = this.products.find(p => Number(p.id_producto) === Number(i.id_producto)) || {};
        return {
          ...i,
          producto_nombre: product.nombre || `Producto #${i.id_producto}`,
          stock_minimo: product.stock_minimo ?? 5,
        };
      });
    },
    crudHeaders() {
      const first = this.crud.rows[0];
      return first ? Object.keys(first) : [];
    },
  },

  async mounted() {
    this.restoreTokenFromHash();
    this.crud.createJson = this.crudExamples[this.crud.table];
    try {
      await this.checkHealth();
      await this.loadAuthConfig();
      await this.getMe(false);
      if (this.currentUser) {
        await this.loadInitialData();
      }
    } finally {
      this.authReady = true;
    }
  },

  methods: {
    async api(path, options = {}) {
      const token = localStorage.getItem('api_token');
      const headers = {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      };
      if (token) headers.Authorization = `Bearer ${token}`;

      const response = await fetch(`${this.API}${path}`, {
        ...options,
        headers,
      });

      const text = await response.text();
      let data = null;
      try {
        data = text ? JSON.parse(text) : {};
      } catch (_) {
        data = { raw: text };
      }

      if (!response.ok) {
        const detail = data.detail || data.message || data.error || `Error HTTP ${response.status}`;
        throw new Error(detail);
      }
      return data;
    },

    async withLoading(callback) {
      this.loading = true;
      try {
        return await callback();
      } finally {
        this.loading = false;
      }
    },

    notify(message, type = 'ok') {
      this.toast = { show: true, type, message };
      window.clearTimeout(this._toastTimer);
      this._toastTimer = window.setTimeout(() => {
        this.toast.show = false;
      }, 3200);
    },

    money(value) {
      return `S/ ${Number(value || 0).toFixed(2)}`;
    },

    pretty(value) {
      return JSON.stringify(value, null, 2);
    },

    statusClass(status) {
      return {
        registrado: 'neutral',
        en_preparacion: 'warning',
        entregado: 'info',
        pagado: 'success',
        cancelado: 'danger',
      }[status] || 'neutral';
    },

    productName(id_producto) {
      const p = this.products.find(x => Number(x.id_producto) === Number(id_producto));
      return p ? p.nombre : `Producto #${id_producto}`;
    },

    async checkHealth() {
      try {
        await this.api('/health');
        this.apiOnline = true;
      } catch (_) {
        this.apiOnline = false;
      }
    },

    async loadAuthConfig() {
      try {
        this.authConfig = await this.api('/auth/config');
      } catch (_) {
        this.authConfig = null;
      }
    },

    async loadInitialData() {
      await this.withLoading(async () => {
        await Promise.allSettled([
          this.loadProducts(),
          this.loadCategories(),
          this.loadTables(),
          this.loadOrders(),
          this.loadReports(),
        ]);
      });
    },

    async setView(view) {
      this.view = view;
      this.audit = null;
      await this.refreshCurrent();
      window.scrollTo({ top: 0, behavior: 'smooth' });
    },

    async refreshCurrent() {
      try {
        if (this.view === 'dashboard') await this.loadInitialData();
        if (this.view === 'mozo') await Promise.all([this.loadProducts(), this.loadCategories(), this.loadTables()]);
        if (this.view === 'pedidos') await this.loadOrders();
        if (this.view === 'inventario') await this.loadInventoryModule();
        if (this.view === 'pagos') await this.loadPayments();
        if (this.view === 'reportes') await this.loadReports();
        if (this.view === 'facturacion') await this.loadSunatModule();
        if (this.view === 'integraciones') await this.loadFutureWork();
        if (this.view === 'crud') await this.loadCrudTable();
        if (this.view === 'logs') await this.loadLogs();
      } catch (error) {
        this.notify(error.message, 'error');
      }
    },

    async loadProducts() {
      const [all, available] = await Promise.all([
        this.api('/productos?limit=200'),
        this.api('/productos/disponibles?limit=200'),
      ]);
      this.products = all.data || [];
      this.availableProducts = available.data || [];
    },

    async loadCategories() {
      const data = await this.api('/categorias?limit=100');
      this.categories = data.data || [];
    },

    async loadTables() {
      const data = await this.api('/mesas?limit=100');
      this.mesas = data.data || [];
    },

    searchProductsDebounced() {
      window.clearTimeout(this.searchTimer);
      this.searchTimer = window.setTimeout(this.searchProducts, 320);
    },

    async searchProducts() {
      const q = this.productSearch.trim();
      try {
        if (!q) {
          const data = await this.api('/productos/disponibles?limit=200');
          this.availableProducts = data.data || [];
          return;
        }
        const data = await this.api(`/productos/buscar?q=${encodeURIComponent(q)}&limit=200`);
        this.availableProducts = data.data || [];
      } catch (error) {
        this.notify(error.message, 'error');
      }
    },

    addToCart(product) {
      const stock = Number(product.stock_actual ?? 0);
      const found = this.cart.find(i => Number(i.id_producto) === Number(product.id_producto));
      const currentQty = found ? Number(found.cantidad) : 0;
      if (currentQty >= stock) {
        this.notify(`Stock insuficiente para ${product.nombre}. Disponible: ${stock}.`, 'error');
        return;
      }
      if (found) {
        found.cantidad += 1;
      } else {
        this.cart.push({
          id_producto: product.id_producto,
          nombre: product.nombre,
          precio: Number(product.precio || 0),
          cantidad: 1,
          stock_actual: stock,
        });
      }
    },

    changeQty(id_producto, delta) {
      const item = this.cart.find(i => Number(i.id_producto) === Number(id_producto));
      if (!item) return;
      const next = Number(item.cantidad) + Number(delta);
      if (next <= 0) {
        this.removeFromCart(id_producto);
        return;
      }
      if (next > Number(item.stock_actual)) {
        this.notify(`Máximo disponible: ${item.stock_actual}.`, 'error');
        return;
      }
      item.cantidad = next;
    },

    removeFromCart(id_producto) {
      this.cart = this.cart.filter(i => Number(i.id_producto) !== Number(id_producto));
    },

    clearCart() {
      this.cart = [];
      this.orderForm.comentario = '';
      this.orderForm.id_mesa = null;
    },

    async createOrder() {
      if (!this.cart.length) {
        this.notify('Agrega productos al carrito antes de registrar el pedido.', 'error');
        return;
      }
      await this.withLoading(async () => {
        const payload = {
          id_usuario: 1,
          id_mesa: this.orderForm.id_mesa || null,
          comentario: this.orderForm.comentario,
          items: this.cart.map(i => ({ id_producto: i.id_producto, cantidad: i.cantidad })),
        };
        const result = await this.api('/funcionalidad/pedidos', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        this.notify(`Pedido #${result.pedido.id_pedido} registrado correctamente.`);
        this.clearCart();
        await Promise.all([this.loadProducts(), this.loadTables(), this.loadOrders(), this.loadReports()]);
      });
    },

    async loadOrders() {
      const data = await this.api('/pedidos?limit=200');
      this.orders = (data.data || []).map(o => ({ ...o, _nextEstado: o.estado }));
    },

    async updateOrderStatus(order) {
      await this.withLoading(async () => {
        const updated = await this.api(`/funcionalidad/pedidos/${order.id_pedido}/estado`, {
          method: 'PATCH',
          body: JSON.stringify({ estado: order._nextEstado }),
        });
        this.notify(`Pedido #${updated.id_pedido} actualizado a ${updated.estado}.`);
        await Promise.all([this.loadOrders(), this.loadTables(), this.loadReports()]);
      });
    },

    async loadAudit(id_pedido) {
      await this.withLoading(async () => {
        this.audit = await this.api(`/funcionalidad/pedidos/${id_pedido}/auditoria`);
      });
    },

    async loadInventoryModule() {
      await Promise.all([
        this.loadProducts(),
        this.loadInventory(),
        this.loadInventoryMovements(),
      ]);
    },

    async loadInventory() {
      const data = await this.api('/inventario?limit=200');
      this.inventory = data.data || [];
    },

    async loadInventoryMovements() {
      const data = await this.api('/inventario_movimientos?limit=100');
      this.inventoryMovements = data.data || [];
    },

    async adjustInventory() {
      if (!this.inventoryForm.id_producto || !this.inventoryForm.cantidad) {
        this.notify('Selecciona un producto e ingresa una cantidad válida.', 'error');
        return;
      }
      await this.withLoading(async () => {
        const result = await this.api('/funcionalidad/inventario/ajuste', {
          method: 'POST',
          body: JSON.stringify(this.inventoryForm),
        });
        this.notify(`Inventario actualizado. Nuevo stock: ${result.stock_nuevo}.`);
        await this.loadInventoryModule();
      });
    },

    async loadPayments() {
      const data = await this.api('/transacciones?limit=100');
      this.transactions = data.data || [];
      if (!this.orders.length) await this.loadOrders();
    },

    async confirmPayment() {
      if (!this.paymentForm.id_pedido) {
        this.notify('Ingresa el ID del pedido que será pagado.', 'error');
        return;
      }
      await this.withLoading(async () => {
        const result = await this.api(`/funcionalidad/pedidos/${this.paymentForm.id_pedido}/pago`, {
          method: 'POST',
          body: JSON.stringify({
            metodo_pago: this.paymentForm.metodo_pago,
            referencia: this.paymentForm.referencia,
          }),
        });
        this.notify(`Pago confirmado por ${this.money(result.monto)}.`);
        this.paymentForm.id_pedido = null;
        this.paymentForm.referencia = '';
        await Promise.all([this.loadPayments(), this.loadOrders(), this.loadReports()]);
      });
    },

    async loadReports() {
      const params = new URLSearchParams();
      if (this.reportFilters.desde) params.set('desde', this.reportFilters.desde);
      if (this.reportFilters.hasta) params.set('hasta', this.reportFilters.hasta);
      const qs = params.toString() ? `?${params.toString()}` : '';
      const [ventas, top, stockBajo, estados, fondo] = await Promise.all([
        this.api(`/reportes/ventas${qs}`),
        this.api('/reportes/productos-mas-vendidos?limit=10'),
        this.api('/reportes/stock-bajo'),
        this.api('/reportes/pedidos-por-estado'),
        this.api('/reportes/fondo-social'),
      ]);
      this.reports = {
        ventas,
        topProducts: top || [],
        stockBajo: stockBajo || [],
        ordersByStatus: estados || [],
        fondoSocial: fondo || {},
      };
    },

    async loadFutureWork() {
      const data = await this.api('/trabajos-futuros');
      this.futureWork = data.trabajos_futuros || [];
    },

    async simulateFuture(item) {
      await this.withLoading(async () => {
        let payload = {
          origen_frontend: 'Vue.js',
          fecha_demo: new Date().toISOString(),
          observacion: `Simulación de ${item.nombre}`,
        };
        if (String(item.endpoint).includes('/sunat/comprobantes')) {
          payload = this.parseJsonEditor(this.sunatForm.manualJson);
        }
        this.integrationResult = await this.api(item.endpoint.replace('/api', ''), {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        this.notify(`${item.nombre} ejecutado correctamente.`);
        if (String(item.endpoint).includes('/sunat/comprobantes')) await this.loadSunatModule();
      });
    },

    async consultRuc() {
      if (!this.sunatForm.ruc) {
        this.notify('Ingresa un RUC para consultar.', 'error');
        return;
      }
      await this.withLoading(async () => {
        this.integrationResult = await this.api(`/sunat/ruc/${encodeURIComponent(this.sunatForm.ruc)}`);
        this.notify('Consulta SUNAT simulada correctamente.');
      });
    },

    async loadSunatModule() {
      const [config, docs] = await Promise.all([
        this.api('/sunat/config'),
        this.api('/sunat/comprobantes?limit=100'),
      ]);
      this.sunatConfig = config;
      this.comprobantes = docs.data || [];
      if (!this.orders.length) await this.loadOrders();
    },

    paidOrdersForSunat() {
      return this.orders.filter(o => o.estado === 'pagado' || Number(o.total) > 0);
    },

    async emitSunatFromPedido() {
      if (!this.sunatForm.id_pedido) {
        this.notify('Selecciona o ingresa el ID del pedido a facturar.', 'error');
        return;
      }
      await this.withLoading(async () => {
        const endpoint = `/sunat/pedidos/${this.sunatForm.id_pedido}/${this.sunatForm.tipo_comprobante}`;
        const payload = {
          cliente: { ...this.sunatForm.cliente },
          observacion: 'Comprobante emitido desde el frontend Vue.js',
        };
        this.integrationResult = await this.api(endpoint, {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        this.notify(`${this.sunatForm.tipo_comprobante} emitida y registrada.`);
        await this.loadSunatModule();
      });
    },

    async emitSunatManual() {
      await this.withLoading(async () => {
        const payload = this.parseJsonEditor(this.sunatForm.manualJson);
        this.integrationResult = await this.api('/sunat/comprobantes', {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        this.notify('Comprobante manual emitido y registrado.');
        await this.loadSunatModule();
      });
    },

    async consultSunatDoc(doc) {
      await this.withLoading(async () => {
        this.integrationResult = await this.api(`/sunat/comprobantes/${doc.id_comprobante}/consultar`, {
          method: 'POST',
          body: JSON.stringify({}),
        });
        this.notify(`Estado consultado para ${doc.serie}-${doc.numero}.`);
        await this.loadSunatModule();
      });
    },

    async cancelSunatDoc(doc) {
      if (!window.confirm(`¿Anular ${doc.serie}-${doc.numero}?`)) return;
      await this.withLoading(async () => {
        this.integrationResult = await this.api(`/sunat/comprobantes/${doc.id_comprobante}/anular`, {
          method: 'POST',
          body: JSON.stringify({ motivo: 'Anulación solicitada desde frontend Vue.js' }),
        });
        this.notify(`Comprobante ${doc.serie}-${doc.numero} anulado.`);
        await this.loadSunatModule();
      });
    },


    async createPedidosYa() {
      await this.withLoading(async () => {
        this.integrationResult = await this.api('/pedidosya/nuevo', { method: 'POST', body: JSON.stringify({}) });
        this.notify('Pedido PedidosYa simulado correctamente.');
      });
    },

    async loadCrudTable() {
      this.crud.createJson = this.crudExamples[this.crud.table] || '{\n\n}';
      const data = await this.api(`/${this.crud.table}?limit=100`);
      this.crud.rows = data.data || [];
    },

    crudRowKey(row) {
      const pk = this.crudPk[this.crud.table];
      return row[pk] || JSON.stringify(row);
    },

    parseJsonEditor(text) {
      try {
        return JSON.parse(text || '{}');
      } catch (error) {
        throw new Error('El JSON ingresado no es válido. Revisa comas, llaves y comillas.');
      }
    },

    async createCrudRecord() {
      await this.withLoading(async () => {
        const payload = this.parseJsonEditor(this.crud.createJson);
        await this.api(`/${this.crud.table}`, {
          method: 'POST',
          body: JSON.stringify(payload),
        });
        this.notify(`Registro creado en ${this.crud.table}.`);
        await this.loadCrudTable();
      });
    },

    async updateCrudRecord() {
      if (!this.crud.updateId) {
        this.notify('Ingresa el ID del registro que deseas actualizar.', 'error');
        return;
      }
      await this.withLoading(async () => {
        const payload = this.parseJsonEditor(this.crud.updateJson);
        await this.api(`/${this.crud.table}/${this.crud.updateId}`, {
          method: 'PATCH',
          body: JSON.stringify(payload),
        });
        this.notify(`Registro ${this.crud.updateId} actualizado.`);
        await this.loadCrudTable();
      });
    },

    async deleteCrudRecord(row) {
      const pk = this.crudPk[this.crud.table];
      const id = row[pk];
      if (!id) return;
      if (!window.confirm(`¿Eliminar registro ${id} de ${this.crud.table}?`)) return;
      await this.withLoading(async () => {
        await this.api(`/${this.crud.table}/${id}`, { method: 'DELETE' });
        this.notify(`Registro ${id} eliminado.`);
        await this.loadCrudTable();
      });
    },

    async loadLogs() {
      const data = await this.api('/logs?limit=100');
      this.logs = data.data || [];
    },

    restoreTokenFromHash() {
      const hash = window.location.hash.replace(/^#/, '');
      if (!hash) return;
      const params = new URLSearchParams(hash);
      const token = params.get('access_token');
      if (token) {
        localStorage.setItem('api_token', token);
        history.replaceState(null, '', window.location.pathname);
        this.notify('Sesión restaurada desde Keycloak.');
      }
    },

    async demoLogin() {
      await this.withLoading(async () => {
        const data = await this.api('/auth/demo-login', { method: 'POST', body: JSON.stringify({}) });
        localStorage.setItem('api_token', data.access_token);
        this.currentUser = data.user;
        this.view = 'dashboard';
        await this.loadInitialData();
        this.notify('Acceso autorizado con token demo.');
      });
    },

    async keycloakLogin() {
      try {
        const config = this.authConfig || await this.api('/auth/config');
        this.authConfig = config;
        if (!config.oidc_keycloak_configurado) {
          this.notify('Keycloak no está configurado. Usa Token demo para exposición offline.', 'error');
          return;
        }
        window.location.href = '/api/auth/oidc/login?next=/app';
      } catch (error) {
        this.notify(error.message, 'error');
      }
    },

    async getMe(showError = true) {
      const token = localStorage.getItem('api_token');
      if (!token) {
        this.currentUser = null;
        return false;
      }
      try {
        const data = await this.api('/auth/me');
        this.currentUser = data.user;
        return true;
      } catch (error) {
        localStorage.removeItem('api_token');
        this.currentUser = null;
        if (showError) this.notify(error.message, 'error');
        return false;
      }
    },

    async logout() {
      // Primero se llama al backend con el Bearer token activo para cerrar la sesión
      // local y terminar la sesión SSO en Keycloak cuando corresponde.
      let backendMessage = 'Sesión cerrada.';
      try {
        const data = await this.api('/auth/logout', { method: 'POST', body: JSON.stringify({}) });
        backendMessage = data.keycloak_revoked
          ? 'Sesión cerrada y sesión SSO de Keycloak finalizada.'
          : 'Sesión cerrada localmente.';
      } catch (_) {
        backendMessage = 'Sesión cerrada localmente.';
      } finally {
        localStorage.removeItem('api_token');
        this.currentUser = null;
        this.cart = [];
        this.view = 'dashboard';
      }
      this.notify(`${backendMessage} Vuelve a autenticarte para ingresar al panel.`);
    },
  },
}).mount('#app');
