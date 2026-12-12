(() => {
    const page = document.querySelector('.about-page');
    if (!page) return;
    page.querySelector('.about-tools').hidden = false;
    const search = document.getElementById('about-search');
    const status = document.getElementById('search-status');
    const expand = document.getElementById('expand-records');
    const recent = document.getElementById('recent-updates');
    const records = [...page.querySelectorAll('.about-record')];
    const collections = [...page.querySelectorAll('.about-collection')];
    const groups = [...page.querySelectorAll('.about-group')];
    const disclosures = [...page.querySelectorAll('.more-records')];
    const navigation = [...page.querySelectorAll('.about-navigation a')];
    const searchable = new Map(records.map(record => [record, record.textContent.toLocaleLowerCase()]));
    let savedOpenState = null;

    const header = document.getElementById('header');
    const measureHeader = () => {
        document.documentElement.style.setProperty('--about-header-height', `${Math.ceil(header.getBoundingClientRect().height)}px`);
    };
    measureHeader();
    if (window.ResizeObserver) new ResizeObserver(measureHeader).observe(header);

    function updateExpandButton() {
        const visible = disclosures.filter(details => !details.hidden && !details.closest('.about-collection').hidden);
        const allOpen = visible.length > 0 && visible.every(details => details.open);
        expand.textContent = allOpen ? '收合紀錄' : '展開全部';
        expand.setAttribute('aria-expanded', String(allOpen));
    }
    disclosures.forEach(details => details.addEventListener('toggle', updateExpandButton));
    expand.addEventListener('click', () => {
        const visible = disclosures.filter(details => !details.hidden && !details.closest('.about-collection').hidden);
        const open = !visible.every(details => details.open);
        visible.forEach(details => { details.open = open; });
        updateExpandButton();
    });

    search.addEventListener('input', () => {
        const query = search.value.trim().toLocaleLowerCase();
        const tokens = query.split(/\s+/).filter(Boolean);
        if (query && !savedOpenState) savedOpenState = new Map(disclosures.map(details => [details, details.open]));
        let count = 0;
        records.forEach(record => {
            const matches = tokens.every(token => searchable.get(record).includes(token));
            record.hidden = !matches;
            if (matches) count += 1;
        });
        disclosures.forEach(details => {
            details.hidden = ![...details.querySelectorAll('.about-record')].some(record => !record.hidden);
            if (query && !details.hidden) details.open = true;
            else if (!query && savedOpenState) details.open = savedOpenState.get(details);
        });
        collections.forEach(collection => {
            collection.hidden = ![...collection.querySelectorAll('.about-record')].some(record => !record.hidden);
        });
        groups.forEach(group => {
            group.hidden = ![...group.querySelectorAll('.about-collection')].some(collection => !collection.hidden);
            const navLink = navigation.find(a => a.hash === `#${group.id}`);
            if (navLink) navLink.hidden = group.hidden;
        });
        recent.hidden = Boolean(query);
        status.textContent = query ? (count ? `共 ${count} 筆結果` : '沒有符合的紀錄') : '';
        if (!query) savedOpenState = null;
        updateExpandButton();
    });

    function revealAnchor() {
        let target;
        try { target = document.getElementById(decodeURIComponent(window.location.hash.slice(1))); }
        catch { return; }
        if (!target) return;
        let parent = target.parentElement;
        while (parent) {
            if (parent.tagName === 'DETAILS') parent.open = true;
            parent = parent.parentElement;
        }
        requestAnimationFrame(() => target.scrollIntoView({ block: 'start' }));
    }
    window.addEventListener('hashchange', revealAnchor);
    if (window.location.hash) revealAnchor();
    navigation[0]?.classList.add('is-active');
    if (window.IntersectionObserver) {
        const observer = new IntersectionObserver(entries => {
            const entry = entries.find(item => item.isIntersecting);
            if (!entry) return;
            navigation.forEach(a => a.classList.toggle('is-active', a.hash === `#${entry.target.id}`));
        }, { rootMargin: '-20% 0px -60% 0px' });
        groups.forEach(group => observer.observe(group));
    }
})();
